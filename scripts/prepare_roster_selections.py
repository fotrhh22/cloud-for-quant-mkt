"""Historical methodology-screen draft generator; NOT the current inclusion rule.

Current inclusion uses the user's CB-exclusion rule and explicit frozen decisions
in review_decisions.json. Do not use this older scorer to exclude non-CB faculty.

This produces a draft, not the review_decisions approval input. Review the draft
and resolve collisions before copying individual decisions into that file.
"""
import json
import re
from urllib.parse import urlparse
from pathlib import Path
from build_census_audit import matches

R = Path('data/collection/2026-12-10/verification')
METHOD = re.compile(r'quantitative|econometric|structural|bayesian|game.theor|causal|statistical|empirical|machine learning|data.driven|mathematical model|economic theor|economic model|analytical model|theoretical model|forecast|response model|industrial organization|choice model|optimization', re.I)
BAD_HOSTS = ('rankless', 'scilit', 'linkedin', 'research.com', 'signalhire', 'ratemyprofessors', 'alphaxiv', 'csauthors', 'opengov', 'adscientificindex', 'wikipedia', 'youtube', 'me.sh')


def evidence(p, quote):
    return dict(quote=quote, url=p['url'], source_file=p.get('source_file', p.get('file', p.get('raw_evidence_file'))),
                access_method=p.get('access_method', 'direct_http'))


def quality(line):
    line = re.sub(r'Quantitative Marketing and Economics|Journal of Economic Theory|Econometric Society', '', line, flags=re.I)
    if len(line) < 20 or not METHOD.search(line):
        return 0
    if re.search(r'\bcourse\b|\bcourses\b|\bcurriculum\b|\bseminar\b|optical networks|mechanical behavior|^Professor .*research staff|^M\.Sc|^Research Workshops|^A doctoral program|^Topics in Quantitative|^Advanced Topics|^Core Research Topics|^Member:|\beditor\b|\beditorial\b|\breferee\b|Econometrics Statistics|Institute.s mission|Pricing Theory and Practice', line, re.I):
        return 0
    if re.search(r'^His research has (?:appeared|been)|^Her research has (?:appeared|been)|^Winner|^Awards|^He is member of|^She is member of|^Professor .*holds a PhD', line, re.I):
        return 0
    score = 0
    if re.search(r'quantitative marketing|quantitative method|quantitative model|econometric|bayesian|game.theor|structural model|structural estimat|statistical (?:model|method|theor)|industrial organization|analytical model|theoretical model|causal inference|machine learning|mathematical model|response model|empirical model|economic theor', line, re.I):
        score += 5
    if re.search(r'research|\b(?:he|she|his|her|my)\b|expertise|methodological', line, re.I):
        score += 3
    if re.search(r'published|journal|editor|award|degree|PhD|Ph.D', line, re.I):
        score -= 3
    return score


def main():
    proposals = json.loads((R/'proposals.json').read_text())
    dossiers = json.loads((R/'dossiers.json').read_text())
    captures = json.loads((R/'web_profile_captures.json').read_text())
    config = json.loads((R/'selection_overrides.json').read_text())
    draft = []
    for p in proposals:
        name, school = p['name'], p['school']
        role = p['appointment_proposal']
        pages = [dict(x, text=json.loads(Path(x['file']).read_text())['text'], source_file=x['file']) for x in dossiers
                 if x['school'] == school and matches(name, x['name'])]
        pages += [dict(x, source_file=x['raw_evidence_file']) for x in captures
                  if matches(name, x['title']) and not any(h in urlparse(x['url']).hostname for h in BAD_HOSTS)]
        # Explicit per-person selectors also allow generic page titles such as
        # Purdue's faculty database, without attributing a colleague's bio.
        selector = config.get('research', {}).get(f'{school}:{name}', config.get('research', {}).get(name))
        selected = None
        if selector:
            pool = pages + [dict(x, source_file=x['raw_evidence_file']) for x in captures]
            pool += [dict(x, text=json.loads(Path(x['file']).read_text())['text'], source_file=x['file'])
                     for x in dossiers if x['school'] == school]
            for page in pool:
                if selector['url'] not in page['url']:
                    continue
                for line in page['text'].splitlines():
                    if re.search(selector['pattern'], line, re.I):
                        selected = evidence(page, line); break
                if selected: break
        else:
            possible = [(quality(line), evidence(page, line)) for page in pages for paragraph in page['text'].splitlines()
                        for line in re.split(r'(?<=[.!?])\s+(?=[A-Z“])', paragraph)]
            possible.sort(key=lambda pair: pair[0], reverse=True)
            if possible and possible[0][0] >= 5:
                selected = possible[0][1]
        role_selector = config.get('appointments', {}).get(name)
        if role_selector:
            role = None
            for page in captures:
                if role_selector['url'] not in page['url']: continue
                lines = page['text'].splitlines()
                if role_selector.get('text_pattern'):
                    hit = re.search(role_selector['text_pattern'], page['text'])
                    if hit:
                        role = evidence(dict(page, source_file=page['raw_evidence_file']), hit.group()); break
                for i, line in enumerate(lines):
                    if re.search(role_selector['name_pattern'], line):
                        for title in lines[i+1:i+6]:
                            if re.search(role_selector['title_pattern'], title, re.I):
                                role = evidence(dict(page, source_file=page['raw_evidence_file']), title); break
                        if role: break
                if role: break
        if role and not any(x in urlparse(role['url']).hostname for x in ['.edu', '.ac.', 'iu.edu']):
            role = None
        rank = ('assistant' if re.search(r'assistant professor', role['quote'], re.I) else
                'associate' if re.search(r'associate professor', role['quote'], re.I) else 'full') if role else None
        if role and role_selector and role_selector.get('rank'): rank=role_selector['rank']
        decision = config.get('classifications', {}).get(name, {})
        status = decision.get('status', 'ready_for_review' if role and selected else 'pending_evidence')
        draft.append(dict(school=school, name=name, status=status, rank=rank,
                          research_class=decision.get('research_class', 'quant'),
                          appointment=role, research=selected,
                          rationale=decision.get('rationale', 'Quant methods or economic modeling evidenced in the selected biography/research record.'),
                          joint_appointment=name in config.get('joint_appointments', []),
                          notes=config.get('notes', {}).get(f'{school}:{name}', config.get('notes', {}).get(name, []))))
    (R/'selection_draft.json').write_text(json.dumps(draft, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(total=len(draft), ready=sum(d['status']=='ready_for_review' for d in draft),
                         pending=[(d['school'],d['name'],not d['appointment'],not d['research']) for d in draft if d['status']=='pending_evidence']),ensure_ascii=False))


if __name__ == '__main__': main()

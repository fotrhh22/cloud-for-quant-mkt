"""Build a reproducible, non-public review queue from captured evidence.

Names in quant_review_names.json are research-review nominations, not approvals.
This intentionally never turns a keyword hit into inclusion_status=included.
"""
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path('data/collection/2026-12-10')

def norm(value):
    value = re.sub(r'([a-z])([A-Z])', r'\1 \2', value)
    return re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower())

def matches(name, value):
    words = norm(value).split()
    return all(w in words for w in norm(name).split())

def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

def main():
    schools=json.loads(Path('data/faculty_directory_sources.json').read_text())['records']
    nominations=json.loads((ROOT/'quant_review_names.json').read_text())
    reviews=json.loads((ROOT/'classification_reviews.json').read_text())
    pages=[dict(json.loads(p.read_text()),evidence_file=str(p)) for p in sorted((ROOT/'profiles').glob('*.json'))]
    directory_pages=[dict(json.loads(p.read_text()),evidence_file=str(p)) for folder in ('directories','supplements') for p in (ROOT/folder).glob('[0-9]*.json')]
    web=json.loads((ROOT/'web_evidence.json').read_text())
    web.extend([{'id':f.name,'raw':f.read_text()} for f in ROOT.glob('web_*.txt')])
    audit=[]; roster=[]; coverage=[]; missing=[]; probes=[]
    for d in pages:
        first=d.get('text','').splitlines()[:1]
        h1=[h['text'] for h in d.get('headings',[]) if h['level']=='h1']
        audit.append({k:d.get(k) for k in ('id','school','listing_name','url','final_url','status','http_status','evidence_file')} | {'h1':h1,'page_title':first[0] if first else None})
    for school in schools:
        s=school['scope_order']; selected=[]
        local=[d for d in pages if d.get('school')==s]
        for name in nominations[str(s)]:
            hits=[d for d in local if matches(name,d.get('listing_name','')) or any(matches(name,h['text']) for h in d.get('headings',[]) if h['level']=='h1') or matches(name,(d.get('text','').splitlines() or [''])[0])]
            # Match names only inside a single link label, never inside a paper bibliography.
            listed=[(d,a) for d in directory_pages if int(Path(d['evidence_file']).stem[:2])==s for a in d.get('links',[]) if matches(name,a.get('text','')) and len(a.get('text',''))<250]
            webhits=[w for w in web if any(matches(name,line) for line in w['raw'].splitlines() if len(line)<250) and (str(w.get('school',''))==str(s) or w['id'] in ('web_directory_fallbacks.txt','web_fallback_details.txt','web_final_profiles.txt','blocked-pilots','web_extra_quant.txt'))]
            if not hits and not listed and not webhits:
                missing.append({'school':s,'name':name,'status':'nomination_not_located_in_captured_roster'});continue
            def identity(d):
                labels=[h['text'] for h in d.get('headings',[]) if h['level']=='h1']+d.get('text','').splitlines()[:1]
                return d.get('status')=='fetched' and any(matches(name,t) for t in labels)
            hits.sort(key=lambda d:(identity(d),len(d.get('text',''))),reverse=True)
            best=hits[0] if hits else None
            valid=bool(best and identity(best)); text=best.get('text','') if valid else ''
            rank_lines=[l for l in text.splitlines() if re.search(r'professor|lecturer|emerit|visiting|instructor',l,re.I) and len(l)<250]
            title=next((l for l in rank_lines if 'professor' in l.lower()),None)
            evidence_lines=[l for l in text.splitlines() if len(l)>50 and re.search(r'research (?:focus|interest|lies|integrat|explor|examin|use)|(?:his|her|my) (?:research|work)|quantitative marketing researcher',l,re.I)]
            item={'school':s,'university':school['university'],'business_school':school['business_school'],'name':name,
                  'review_status':'pending','inclusion_status':'pending','research_class':'undetermined',
                  'nomination':'Quant / method-intensive marketing review; mixed Strategy/CB must be checked',
                  'profile_url':best['url'] if best else (listed[0][1]['url'] if listed else None),
                  'profile_identity_observed':valid,'profile_fetch_status':best.get('status') if best else 'not_fetched',
                  'title_candidate':title,'research_excerpt_candidates':evidence_lines[:3],
                  'evidence_files':sorted(set([d['evidence_file'] for d in hits]+[d['evidence_file'] for d,a in listed]+['data/collection/2026-12-10/'+w['id'] if w['id'].endswith('.txt') else 'data/collection/2026-12-10/web_evidence.json#'+w['id'] for w in webhits])),
                  'issues':[]}
            if not valid:item['issues'].append('Individual profile not retrieved or identity not present in parsed HTML; directory/search evidence only.')
            if s==15:item['issues'].append('College-wide directory includes Johnson, Dyson and Nolan; school scope requires review.')
            if name=='Jessica Fong':item['issues'].append('Michigan and Maryland pages coexist; current primary appointment requires conflict resolution.')
            if name=='Isamar Troncoso':item['issues'].append('Official listing marks leave; appointment status needs review.')
            if title and re.search(r'emerit|visiting|clinical|teaching|practice|instruction|lecturer',title,re.I):item['issues'].append('Title candidate may be outside regular assistant/associate/full scope; check current title manually.')
            decision=next((r for r in reviews if r['school']==s and r['name']==name),None)
            if decision:
                # Require the quoted proof to occur in a captured profile, not a search guess.
                proof=next((d for d in hits if decision['evidence_phrase'] in d.get('text','')),None)
                if proof:
                    item.update(research_class=decision['research_class'],research_review=decision,review_status='research_evidence_reviewed')
                    if decision['decision']=='exclude':item.update(inclusion_status='excluded',review_status='excluded')
            if s==1 and name=='Giovanni Compiani':item.update(review_status='pilot_reviewed',inclusion_status='included',research_class='quant',title_candidate='Associate Professor of Marketing')
            roster.append(item);selected.append((item,best if valid else None))
        # One example per school; detection is a feasibility screen, not a reviewed extraction.
        selected.sort(key=lambda pair:(pair[0]['review_status']=='pilot_reviewed',bool(pair[1]),len(pair[1].get('headings',[])) if pair[1] else 0),reverse=True)
        if selected:
            item,d=selected[0]; hs=d.get('headings',[]) if d else []; text=d.get('text','') if d else ''; links=d.get('links',[]) if d else []
            def heading(pattern):return [h['text'] for h in hs if re.search(pattern,h['text'],re.I)]
            def link(pattern):return [a['url'] for a in links if re.search(pattern,a.get('text',''),re.I)]
            photo=[a.get('src') for a in d.get('images',[]) if norm(item['name'].split()[-1]) in norm(a.get('alt',''))] if d else []
            probes.append({'school':s,'name':item['name'],'profile_url':item['profile_url'],'identity_observed':bool(d),'assessment':'heuristic_screen_requires_manual_review','evidence_file':d['evidence_file'] if d else item['evidence_files'][0],
                           'about_headings':heading(r'^(about|biography|bio|profile)$'),
                           'education_headings':heading(r'education|educational|academic background'),
                           'education_in_body_detected':bool(re.search(r'Ph\.?\s?D\.?|doctorate|earned.{0,60}degree',text,re.I)),
                           'interest_headings':heading(r'research interest|research expertise|research areas'),
                           'keyword_headings':heading(r'^keywords?$'),
                           'research_headings':heading(r'publication|working paper|selected paper|research in progress'),
                           'cv_links':link(r'curriculum|\bcv\b|\bvita\b'), 'personal_site_links':link(r'personal (?:web|page)|\bwebsite\b|homepage'),
                           'photo_url_candidates':photo,'missing_interpretation':'No match means not detected in this parsed source, not unavailable on the website.'})
        coverage.append({'school':s,'university':school['university'],'business_school':school['business_school'],'directory_url':school['url'],
                         'profile_requests':len(local),'fetched':sum(d.get('status')=='fetched' for d in local),'review_candidates':len(selected),
                         'census_status':'needs_review','complete':False,'limitations':'Provisional research-review shortlist; pagination, dynamic pages, rank, Quant/Hybrid classification and current affiliation not fully reconciled.'})
    dump(ROOT/'faculty_candidate_audit.json',audit);dump(ROOT/'quant_faculty_review.json',roster);dump(ROOT/'school_coverage.json',coverage);dump(ROOT/'field_feasibility_35.json',probes);dump(ROOT/'unresolved_nominations.json',missing)
    with (ROOT/'quant_faculty_review.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['school','university','business_school','name','review_status','inclusion_status','research_class','profile_url','profile_identity_observed','profile_fetch_status','title_candidate','issues']);writer.writeheader()
        for row in roster:writer.writerow({k:json.dumps(row[k],ensure_ascii=False) if isinstance(row[k],list) else row[k] for k in writer.fieldnames})
    lines=['# 35개교 Quant 교수 조사 — 검토용 후보','', '2026-12-10. **완료된 전수 명단이 아니다.** 아래 이름은 수집 원문에 위치한 분야 검토 후보다. Quant/Hybrid와 정규 재직·직급이 함께 검증되어야 공개 목록으로 승격한다. 파일의 pending은 미검증이며 부적격 판정을 뜻하지 않는다.','', '| # | 대학 / 경영대학 | 검토 후보 | 프로필 요청 / HTML 수신 |','| --- | --- | --- | --- |']
    for c in coverage:
        people=[r['name'] for r in roster if r['school']==c['school'] and r['inclusion_status']!='excluded']
        lines.append(f"| {c['school']} | {c['university']} · {c['business_school']} | {', '.join(people) or '원문 추가 확인 필요'} | {c['profile_requests']} / {c['fetched']} |")
    lines+=['','상세 URL·증거 파일·충돌 사유: `quant_faculty_review.json`. HTTP 200은 인물 본문 확보나 최신성 검증을 뜻하지 않는다. 대상별 접근 결과는 `faculty_candidate_audit.json`, 1명씩 필드 탐지 결과는 `field_feasibility_35.json`에 있다.','', '명예·방문·강의·학생·별세 인물, 다른 학과 및 인물 아닌 링크는 원문 후보 감사 파일에는 남지만 공개 서비스 승인은 받지 않는다.']
    (ROOT/'ROSTER_REVIEW.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'profile_requests':len(pages),'fetch_status':dict(Counter(d['status'] for d in pages)),'review_candidates':len(roster),'represented_schools':len(set(r['school'] for r in roster)),'school_examples':len(probes),'unresolved_nominations':len(missing),'approved':sum(r['inclusion_status']=='included' for r in roster)},ensure_ascii=False))

if __name__=='__main__':main()

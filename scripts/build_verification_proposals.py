"""Collect evidence for reviewer-selected people. Missing proof stays unresolved."""
import json,re
from pathlib import Path
from build_census_audit import matches,norm

ROOT=Path('data/collection/2026-12-10')
METHOD=re.compile(r'quantitative|econometric|structural|bayesian|game.theor|causal|statistical|empirical|machine learning|data.driven|mathematical model|economic theor|economic model|analytical model|theoretical model|forecast|response model|industrial organization|choice model|field experiment|optimization',re.I)

def main():
    dossiers=json.loads((ROOT/'verification/dossiers.json').read_text());intents=json.loads((ROOT/'verification/review_intents.json').read_text());indexed=json.loads((ROOT/'verification/web_profile_captures.json').read_text());out=[]
    for school,names in intents.items():
        for name in names:
            pages=[]
            for row in dossiers:
                if row['school']==int(school) and matches(name,row['name']):
                    data=json.loads(Path(row['file']).read_text());pages.append(dict(row,text=data['text'],source_file=row['file'],access_method=data.get('access_method','direct_http')))
            for row in indexed:
                if matches(name,row['title']) and not any(w in row['title'].lower() for w in ['emerit','vita','cv','newsletter','working paper']):
                    # Same person's off-campus page is research evidence, never appointment proof.
                    pages.append(dict(row,source_file=row['raw_evidence_file'],title_candidates=[],name=name))
            for f in (ROOT/'verification/personal').glob('*.json'):
                d=json.loads(f.read_text())
                if d.get('school')==int(school) and matches(name,d.get('listing_name','')) and d.get('text'):
                    pages.append(dict(d,source_file=str(f),access_method='officially_linked_personal',title_candidates=[]))
            role=[];proof=[]
            # Directory evidence is scoped to one person's row, never a nearby colleague.
            directory_hosts={11:'www.hbs.edu',25:'new.business.purdue.edu'}
            from urllib.parse import urlparse
            if int(school) in directory_hosts:
                for p in indexed:
                    if urlparse(p['url']).netloc != directory_hosts[int(school)]:continue
                    if not ('faculty.aspx' in p['url'] or 'marketing/faculty.php' in p['url']):continue
                    lines=p['text'].splitlines()
                    for i,line in enumerate(lines):
                        if len(line)<150 and not line.startswith('Image') and norm(name) in norm(line):
                            for title in lines[i+1:i+6]:
                                if re.search('professor',title,re.I):
                                    if not re.search('emerit|clinical|visiting|practice',title,re.I):role.append(dict(quote=title,subject_label=line,url=p['url'],source_file=p['raw_evidence_file'],access_method='web_indexed_directory_row'))
                                    break
            for p in pages:
                titles=p.get('title_candidates',[])
                if not titles and p.get('access_method')=='web_indexed_capture':
                    lines=p['text'].splitlines();idx=next((i for i,l in enumerate(lines) if l.startswith('# ') and matches(name,l)),0)
                    titles=[l for l in lines[idx:idx+40] if re.search('professor',l,re.I) and len(l)<180 and not re.search(r'emerit|\d{4}|Image|Professor .*research',l,re.I)]
                for title in titles[:3]:
                    if re.search(r'professor',title,re.I) and not re.search(r'emerit|clinical|lecturer|practice|visiting|instruction|^Professor .*research|\d{4}',title,re.I):
                        role.append(dict(quote=title,url=p['url'],source_file=p['source_file'],access_method=p['access_method']))
                previous=''
                for line in p['text'].splitlines():
                    if METHOD.search(line) and (len(line)>45 or re.search('Research Interests|Research Areas|Research Expertise|Areas of Interest',previous,re.I)) and not re.search(r'\bcourse\b|\bcourses\b|\bseminar\b|\bcurriculum\b|^Abstract:|^Prereq|^MKTG|^BUSML|^\d{4}|^Review of|^Editorial|^Co-Editor|^Associate Editor|^\*|^\[',line,re.I):
                        if (re.search(r'research|\b(?:he|she|his|her|my)\b|expertise|interest|Methodological|model|methods|theory',line,re.I) or re.search('Research Interests|Research Areas|Research Expertise|Areas of Interest',previous,re.I)) and not re.search(r'^globally recognized|^faculty recruitment|^fellowship|^students have|^Her research has been published|^His research has appeared',line):
                            proof.append(dict(quote=line,url=p['url'],source_file=p['source_file'],access_method=p['access_method']))
                    if line.strip():previous=line
            # Prefer a current profile title; distinguish rank from a named chair title.
            preferred=next((r for r in role if re.search('assistant|associate',r['quote'],re.I)),role[0] if role else None)
            if preferred and preferred['access_method']!='direct_http':preferred=next((r for r in role if r['access_method']=='direct_http'),preferred)
            research=next((p for p in proof if re.search('research|expertise|interest',p['quote'],re.I) and not re.search('teaches|teaching|journal|Journal|published|PhD|Ph.D',p['quote'])),proof[0] if proof else None)
            out.append(dict(school=int(school),name=name,appointment_proposal=preferred,research_proposal=research,alternative_titles=role[:5],alternative_research=proof[:6],status='needs_reviewer_decision',missing=[k for k,v in [('appointment',preferred),('research',research)] if not v]))
    (ROOT/'verification/proposals.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'proposals':len(out),'with_both_evidence':sum(not x['missing'] for x in out),'missing':[(x['school'],x['name'],x['missing']) for x in out if x['missing']]},ensure_ascii=False))
if __name__=='__main__':main()

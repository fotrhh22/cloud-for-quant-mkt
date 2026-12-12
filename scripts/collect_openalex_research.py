"""All-roster, resumable OpenAlex collection. No AI calls or paper downloads.
Identity checks and allowlist filtering are independent. Raw responses are cached.
"""
import argparse,collections,concurrent.futures,gzip,hashlib,json,re,unicodedata,uuid
from pathlib import Path
from openalex_client import api,ROOT,APIError
OUT=ROOT/'data/openalex_collection';RECORDS=OUT/'faculty';RECORDS.mkdir(exist_ok=True)
NS=uuid.UUID('1e4231c9-fcd7-5a50-9aa5-0c0d547064b5')
def norm(s):
 s=''.join(' ' if unicodedata.category(c)=='Pd' else c for c in s).replace('ı','i');s=unicodedata.normalize('NFKD',s.replace('’',"'").replace('‘',"'"));return re.sub(r'[^a-z0-9]+',' ',s.encode('ascii','ignore').decode().lower()).strip()
def titlekey(s):return norm(re.sub(r'^(?:EXPRESS|Research Article|Research Note)\s*:\s*','',s,flags=re.I))
def title_match(title,text):
 words=norm(title).split()
 if len(words)<4:return False
 if ' '.join(words) in text:return True
 shingles=[' '.join(words[i:i+6]) for i in range(max(0,len(words)-5))]
 return len(shingles)>=2 and sum(s in text for s in shingles)>=max(2,len(shingles)*.75)
def doi(s):return (s or '').lower().removeprefix('https://doi.org/').removeprefix('http://doi.org/').split('?')[0].strip()
def abstract(index):
 if not index:return None
 positions={i:w for w,ps in index.items() for i in ps}
 return ' '.join(positions.get(i,'') for i in range(max(positions)+1)) if positions else None
def full_name_matches(name,author):
 a=norm(name).split();b=norm(author).split()
 if not a or not b or a[-1] not in b:return False
 first={'guenter':'gunter','blake':'blakeley','tim':'timothy','jeff':'jeffrey','bobby':'robert'}.get(a[0],a[0])
 return first in b or a[0] in b or (len(a[0])==1 and any(t.startswith(a[0]) for t in b))
def author_name_matches(name,author):
 a=norm(name).split();b=norm(author).split()
 return full_name_matches(name,author) or bool(a and b and a[-1] in b and any(t[0]==a[0][0] for t in b[:-1]))
def institution_id(university):
 d=api('institutions',{'search':university,'per_page':5})
 hits=[r for r in d['results'] if institution_matches(university,r['display_name'])]
 return hits[0]['id'] if hits else None
def institution_matches(name,inst):
 a=norm(name).replace('the ','');b=norm(inst).replace('the ','')
 aliases={'University of California, Berkeley':['university of california berkeley'],'University of North Carolina at Chapel Hill':['university of north carolina chapel hill'],'University of Illinois at Urbana-Champaign':['university of illinois urbana champaign'],'University of Wisconsin-Madison':['university of wisconsin madison'],'University of Texas at Austin':['university of texas austin']}
 return a==b or (len(a)>14 and (a in b or b in a)) or b in aliases.get(name,[])
def venue_for(w,policy):
 if w.get('is_retracted') or w.get('is_pulled'):return None,'retracted_or_pulled'
 if doi(w.get('doi')).startswith(('10.2139/','10.3386/','10.48550/arxiv.')):return None,'working_paper_or_preprint_doi'
 if w.get('type') in {'preprint','report','dissertation','dataset','editorial','letter','erratum','peer-review'}:return None,'not_eligible_publication_type'
 if w.get('type') not in {'article','review','book-chapter','proceedings-article'}:return None,'not_eligible_publication_type'
 excluded_ids={s for v in policy.get('excluded_journals',[]) for s in v['source_ids']}
 if ((w.get('primary_location') or {}).get('source') or {}).get('id') in excluded_ids:return None,'excluded_venue'
 locations=[w.get('primary_location') or {}]+w.get('locations',[])
 for loc in locations:
  src=loc.get('source') or {};sid=src.get('id');name=src.get('display_name','')
  if src.get('type')=='repository':continue
  for v in policy.get('conditional_journals',[]):
   if sid in v['source_ids'] and src.get('type')=='journal' and w.get('type') in {'article','review'}:
    from publication_text_utils import decision_for
    decision=decision_for(w,(policy.get('conditional_ai_filter') or {}).get('classifier_version','marketing-text-v2'))
    if decision['status']=='include':return {'source_id':sid,'source_name':name,'venue_name':v['name'],'venue_type':'journal','landing_page_url':loc.get('landing_page_url'),'location_version':loc.get('version'),'ai_decision':decision},None
    return None,'conditional_ai_excluded' if decision['status']=='exclude' else 'conditional_ai_pending'
  for v in policy['journals']:
   if sid and sid in v['source_ids'] and src.get('type')=='journal' and w.get('type') in {'article','review'}:
    return {'source_id':sid,'source_name':name,'venue_name':v['name'],'venue_type':'journal','landing_page_url':loc.get('landing_page_url'),'location_version':loc.get('version')},None
  if 'workshop' in name.lower() or 'companion' in name.lower():continue
  for v in policy['conferences']:
   if src.get('type') in {'conference','book series','journal'} and any(norm(p) in norm(name) for p in v['source_title_patterns']):
    return {'source_id':sid,'source_name':name,'venue_name':v['name'],'venue_type':'conference','landing_page_url':loc.get('landing_page_url'),'location_version':loc.get('version')},None
 return None,'outside_venue_allowlist'
def all_works(author_id):
 aid=author_id.rsplit('/',1)[-1];pilot=ROOT/'data/openalex_pilot'/f'{aid}-works.json'
 from openalex_client import refresh_requested
 if pilot.exists() and not refresh_requested():
  d=json.loads(pilot.read_text())
  if len(d['results'])==d['meta']['count']:return d['results'],{'count':d['meta']['count'],'fetched':len(d['results']),'complete':True,'cache':'pilot'}
 cursor='*';works={};expected=None;pages=0
 while cursor:
  d=api('works',{'filter':'authorships.author.id:'+aid,'sort':'publication_date:desc','per_page':100,'cursor':cursor,'select':'id,doi,title,publication_year,publication_date,type,primary_location,locations,authorships,is_retracted,is_pulled,abstract_inverted_index,keywords,topics'});pages+=1;expected=d['meta']['count']
  for w in d['results']:works[w['id']]=w
  nxt=d['meta'].get('next_cursor')
  if not d['results'] or not nxt:break
  if nxt==cursor:raise APIError('cursor_did_not_advance')
  cursor=nxt
 return list(works.values()),{'count':expected,'fetched':len(works),'complete':len(works)==expected,'pages':pages}
def official_evidence(person,profiles):
 entry=profiles.get((person['university_order'],person['name']));path=ROOT/entry['record_file'] if entry and entry.get('record_file') else None;d=json.loads(path.read_text()) if path and path.is_file() else {}
 text=' '.join(w.get('citation_raw') or w.get('title') or '' for w in d.get('works',[]));dois={doi(x) for w in d.get('works',[]) for x in w.get('doi_candidates',[])}
 cvpath=ROOT/'data/education_collection/attempts'/f"{person['id']}.json";cv=json.loads(cvpath.read_text()) if cvpath.exists() else {}
 cvtext=' '.join(p['text'] for p in cv.get('pages',[]))
 return norm(text+' '+cvtext),dois,{'cv':str(cvpath.relative_to(ROOT)) if cvpath.exists() else None,'official':str(path.relative_to(ROOT)) if path and path.is_file() else None}
def collect(person,profiles,universities,policy):
 dest=RECORDS/(person['id']+'.json')
 if dest.exists():
  from reapply_openalex_venue_policy import filter_record
  cached=json.loads(dest.read_text());filter_record(cached,policy);return cached
 base={'faculty_id':person['id'],'name':person['name'],'university_id':person['university_id'],'checked_on':'2026-12-11','author_ids':[],'research_works':[],'candidates':[],'excluded_counts':{},'status':'needs_author_review'}
 try:
  evidence,dois,files=official_evidence(person,profiles);base['evidence_files']=files
  pilot=ROOT/'data/openalex_pilot'/f"{person['id']}-authors.json"
  authors=json.loads(pilot.read_text()) if pilot.exists() else api('authors',{'search':person['name'],'per_page':5})
  valid=[a for a in authors['results'] if author_name_matches(person['name'],a['display_name'])]
  if not valid or not any(any(institution_matches(universities[person['university_id']],i['display_name']) for i in a.get('last_known_institutions') or []) for a in valid):
   iid=institution_id(universities[person['university_id']])
   if iid:
    extra=api('authors',{'search':person['name'],'filter':'affiliations.institution.id:'+iid.rsplit('/',1)[-1],'per_page':10})
    byid={a['id']:a for a in valid}
    byid.update({a['id']:a for a in extra['results'] if author_name_matches(person['name'],a['display_name'])});valid=list(byid.values())
  affiliated=[a for a in valid if any(institution_matches(universities[person['university_id']],i['display_name']) for i in (a.get('last_known_institutions') or [])) or any(institution_matches(universities[person['university_id']],i['institution']['display_name']) for i in (a.get('affiliations') or []))]
  if affiliated:valid=affiliated
  datasets={}
  for a in valid:
   aid=a['id'];works,paging=all_works(aid);datasets[aid]=works
   matches=[{'id':w['id'],'title':w.get('title'),'doi':w.get('doi')} for w in works if (doi(w.get('doi')) and doi(w.get('doi')) in dois) or title_match(w.get('title') or '',evidence)]
   institutions=[i['display_name'] for i in a.get('last_known_institutions') or []]+[i['institution']['display_name'] for i in a.get('affiliations') or []]
   affiliation=any(institution_matches(universities[person['university_id']],i) for i in institutions)
   base['candidates'].append({'author_id':aid,'display_name':a['display_name'],'orcid':a.get('orcid'),'institutions':sorted(set(institutions)),'institution_match':affiliation,'current_institutions':[i['display_name'] for i in a.get('last_known_institutions') or []],'current_institution_match':any(institution_matches(universities[person['university_id']],i['display_name']) for i in a.get('last_known_institutions') or []),'source_work_matches':matches,'paging':paging})
  candidates=base['candidates'];strong=[c for c in candidates if len(c['source_work_matches'])>=2 or (len(c['source_work_matches'])>=1 and c['institution_match'])]
  if strong:
   selected=strong;base['identity_method']='source_work_titles_or_dois';base['status']='matched'
  else:
   affiliated=[c for c in candidates if c['current_institution_match'] and full_name_matches(person['name'],c['display_name'])]
   if len(affiliated)==1:selected=affiliated;base['identity_method']='exact_name_and_institution';base['status']='matched'
   else:selected=[];base['status']='author_not_found' if not candidates else 'needs_author_review'
  base['author_ids']=[c['author_id'] for c in selected]
  if any(not c['paging']['complete'] for c in selected):base['status']='incomplete_paging';selected=[];base['author_ids']=[]
  raw={w['id']:w for c in selected for w in datasets[c['author_id']]};base['raw_work_count']=len(raw);base['all_candidate_work_count']=sum(len(w) for w in datasets.values())
  # Work-level evidence protects against mixed profiles, independently of author selection.
  verified_coauthors=set()
  for w in raw.values():
   if any(m['id']==w['id'] for c in selected for m in c['source_work_matches']):
    verified_coauthors.update((a.get('author') or {}).get('id') for a in w.get('authorships',[]) if (a.get('author') or {}).get('id') not in base['author_ids'])
  groups={};excluded=collections.Counter();quarantined=[]
  for w in raw.values():
   venue,reason=venue_for(w,policy)
   if not venue:excluded[reason]+=1;continue
   own=[a for a in w.get('authorships',[]) if (a.get('author') or {}).get('id') in base['author_ids']]
   source_match=any(m['id']==w['id'] for c in selected for m in c['source_work_matches'])
   affiliations=[i['display_name'] for a in own for i in a.get('institutions',[])]
   affiliation_match=any(institution_matches(universities[person['university_id']],i) for i in affiliations)
   coauthor_match=any((a.get('author') or {}).get('id') in verified_coauthors for a in w.get('authorships',[]))
   # Outside current affiliation is not rejection: people move; uncertain records are quarantined.
   if affiliations and not (source_match or affiliation_match or coauthor_match):
    quarantined.append({'id':w['id'],'title':w['title'],'affiliations':affiliations,'reason':'work_identity_needs_review'});continue
   authors=[{'id':(a.get('author') or {}).get('id'),'name':(a.get('author') or {}).get('display_name'),'position':i+1} for i,a in enumerate(w.get('authorships',[]))]
   record={'id':w['id'],'doi':doi(w.get('doi')) or None,'title':w['title'],'year':w.get('publication_year'),'publication_date':w.get('publication_date'),'type':'published','openalex_type':w.get('type'),'venue':venue['venue_name'],'venue_type':venue['venue_type'],'source_id':venue['source_id'],'source_name':venue['source_name'],'url':('https://doi.org/'+doi(w['doi'])) if w.get('doi') else venue['landing_page_url'] or w['id'],'abstract':abstract(w.get('abstract_inverted_index')),'authors':authors,'identity_evidence':{'source_match':source_match,'institution_match':affiliation_match,'known_coauthor_match':coauthor_match,'affiliations':affiliations},'openalex_keywords':w.get('keywords') or [],'openalex_topics':w.get('topics') or [],'raw_work_ids':[w['id']]}
   key='doi:'+record['doi'] if record['doi'] else 'title:'+titlekey(record['title'])+'|'+','.join(sorted(a['id'] or a['name'] for a in authors))
   if key in groups:groups[key]['raw_work_ids'].append(w['id']);continue
   groups[key]=record
  base['research_works']=sorted(groups.values(),key=lambda w:(w['year'] or 0,w['publication_date'] or ''),reverse=True);base['excluded_counts']=dict(excluded);base['quarantined_works']=quarantined
  base['research_count']=len(base['research_works'])
 except Exception as e:
  base['status']='api_error';base['error']=str(e)[:200] if isinstance(e,APIError) else type(e).__name__+(':'+str(e) if isinstance(e,KeyError) else '')
 dest.write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n');return base

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--retry-unresolved',action='store_true');parser.add_argument('--retry-errors',action='store_true');args=parser.parse_args()
 if args.retry_unresolved or args.retry_errors:
  for path in RECORDS.glob('*.json'):
   if (json.loads(path.read_text())['status']!='matched' if args.retry_unresolved else json.loads(path.read_text())['status']=='api_error'):path.unlink()
 cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());profiles={(r['school'],r['name']):r for r in json.loads((ROOT/'data/collection/2026-12-11/html_collection/roster_report.json').read_text())['results']};universities={r['id']:r['name'] for r in cat['universities']};results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(collect,p,profiles,universities,policy) for p in cat['faculty']]
  for future in concurrent.futures.as_completed(futures):
   results.append(future.result())
   if len(results)%20==0:print(json.dumps({'processed':len(results),'matched':sum(r['status']=='matched' for r in results),'papers':sum(len(r['research_works']) for r in results),'errors':sum(r['status']=='api_error' for r in results)}),flush=True)
 results.sort(key=lambda r:(int(r['university_id'][1:]),r['name']));summary={'faculty_total':len(results),'status_counts':dict(collections.Counter(r['status'] for r in results)),'faculty_with_research':sum(bool(r['research_works']) for r in results),'faculty_without_research':sum(not r['research_works'] for r in results),'faculty_work_links':sum(len(r['research_works']) for r in results),'unique_works':len({w['id'] for r in results for w in r['research_works']}),'with_abstract':sum(bool(w['abstract']) for r in results for w in r['research_works']),'quarantined_work_links':sum(len(r.get('quarantined_works',[])) for r in results)}
 (OUT/'results.json').write_text(json.dumps({'checked_on':'2026-12-11','policy_file':'data/openalex_venue_policy.json','summary':summary,'records':results},ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary),flush=True)
if __name__=='__main__':main()

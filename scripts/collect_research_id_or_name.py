"""Shared publication policy: known IDs first, printed names when IDs are absent.
No affiliation or homonym checks in this user-selected collection mode.
"""
import argparse,collections,concurrent.futures,json
from pathlib import Path
from datetime import datetime,timezone
from openalex_client import ROOT,api
from collect_openalex_research import all_works,venue_for,doi,abstract,titlekey
from investigate_name_only import name_matches,ALIASES
from publication_text_utils import review_input,input_hash,decision_for
OUT=ROOT/'data/openalex_publication_lookup';OUT.mkdir(exist_ok=True)
FIELDS='id,doi,title,publication_year,publication_date,type,primary_location,locations,authorships,is_retracted,is_pulled,abstract_inverted_index,keywords,topics'
def names_for(person):return [person['name']]+ALIASES.get(person['name'],[])
def lookup_source_ids(catalog,policy):
 sources = {
  source for journal in policy['journals'] + policy.get('conditional_journals', [])
  for source in journal['source_ids']
 }
 sources.update(catalog.get('conference_source_ids', []))
 for faculty in catalog['faculty']:
  for work in faculty.get('research_works', []):
   if work.get('venue_type') == 'conference' and work.get('source_id'):
    sources.add(work['source_id'])
 return sorted({source.rsplit('/', 1)[-1] for source in sources})

def name_works(person,sources):
 raw={};queries=[]
 for name in names_for(person):
  cursor='*';found={};timed=False;expected=0
  while cursor:
   d=api('works',{'filter':'raw_author_name.search:'+name+',locations.source.id:'+'|'.join(sources),'sort':'publication_date:desc','per_page':100,'cursor':cursor,'select':FIELDS});expected=d['meta']['count'];timed|=d['meta'].get('timed_out',False)
   for w in d['results']:found[w['id']]=w
   nxt=d['meta'].get('next_cursor')
   if not nxt or not d['results']:break
   if nxt==cursor:raise RuntimeError('cursor_did_not_advance')
   cursor=nxt
  assert len(found)==expected and not timed,'incomplete_name_query'
  raw.update({wid:w for wid,w in found.items() if any(name_matches(name,a.get('raw_author_name') or a.get('author',{}).get('display_name') or '') for a in w.get('authorships',[]))});queries.append({'name':name,'fetched':len(found),'expected':expected,'complete':True})
 return raw,queries

def collect(person,previous,policy,sources):
 ids=previous['author_ids'];raw={};queries=[]
 if ids:
  for aid in ids:
   ws,paging=all_works(aid);assert paging['complete'];raw.update({w['id']:w for w in ws});queries.append({'author_id':aid,**paging})
 else:raw,queries=name_works(person,sources)
 groups={};pending=[];excluded=collections.Counter();conditional_ids={s for v in policy.get('conditional_journals',[]) for s in v['source_ids']}
 for w in raw.values():
  venue,reason=venue_for(w,policy)
  if not venue:
   excluded[reason]+=1
   if reason=='conditional_ai_pending':
    locations=[w.get('primary_location') or {}]+w.get('locations',[]);source=next((loc.get('source') for loc in locations if (loc.get('source') or {}).get('id') in conditional_ids),{})
    pending.append({**review_input(w),'venue':source.get('display_name'),'source_id':source.get('id'),'faculty_id':person['id'],'input_hash':input_hash(w),'status':'pending'})
   continue
  matched=[(i,a) for i,a in enumerate(w.get('authorships',[]),1) if a.get('author',{}).get('id') in ids] if ids else []
  if not matched:matched=[(i,a) for i,a in enumerate(w.get('authorships',[]),1) if any(name_matches(n,a.get('raw_author_name') or a.get('author',{}).get('display_name') or '') for n in names_for(person))]
  if not matched:excluded['matching_byline_missing']+=1;continue
  authors=[{'id':a.get('author',{}).get('id'),'name':a.get('raw_author_name') or a.get('author',{}).get('display_name') or 'Unknown','position':i} for i,a in enumerate(w.get('authorships',[]),1)]
  record={'id':w['id'],'doi':doi(w.get('doi')) or None,'title':w['title'],'year':w.get('publication_year'),'publication_date':w.get('publication_date'),'type':'published','openalex_type':w['type'],'venue':venue['venue_name'],'venue_type':venue['venue_type'],'source_id':venue['source_id'],'source_name':venue['source_name'],'url':w.get('doi') or venue.get('landing_page_url') or w['id'],'abstract':abstract(w.get('abstract_inverted_index')),'authors':authors,'faculty_author_position':matched[0][0],'identity_evidence':{'method':'author_id' if ids else 'printed_name','name_variants':names_for(person),'affiliation_filter':False,'homonym_filter':False},'ai_decision':venue.get('ai_decision'),'raw_work_ids':[w['id']],'openalex_keywords':w.get('keywords') or [],'openalex_topics':w.get('topics') or []}
  key=record['doi'] or titlekey(w['title'])+'|'+','.join(a['name'] for a in authors)
  if key in groups:groups[key]['raw_work_ids'].append(w['id'])
  else:groups[key]=record
 result={**previous,'checked_on':datetime.now(timezone.utc).isoformat(),'author_ids':ids,'status':'matched' if ids else 'name_matched' if groups else 'name_no_results','identity_method':'author_id_publication_filter' if ids else 'printed_name_fallback','identity_note':'Name fallback is a heuristic, not verified author identity','research_works':sorted(groups.values(),key=lambda w:(w['year'] or 0,w['publication_date'] or ''),reverse=True),'research_count':len(groups),'lookup_queries':queries,'venue_policy_version':policy['version'],'conditional_ai_pending':pending,'excluded_counts':dict(excluded),'raw_work_count':len(raw),'quarantined_works':[]}
 if not ids:result['previous_candidates']=result.get('candidates',[]);result['candidates']=[]
 (OUT/(person['id']+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'name':person['name'],'lookup':'id' if ids else 'name','published':len(groups),'ai_pending':len(pending)}),flush=True);return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--all',action='store_true');parser.add_argument('--refresh',action='store_true');args=parser.parse_args()
 if args.refresh:
  from openalex_client import set_refresh_mode
  set_refresh_mode()
 cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());previous={r['faculty_id']:r for r in json.loads((ROOT/'data/openalex_collection/results.json').read_text())['records']};target=set() if args.all else {r['id'] for r in json.loads((ROOT/'data/openalex_resolution/targets.json').read_text())};people=cat['faculty'] if args.all else [r for r in cat['faculty'] if r['id'] in target]
 sources=lookup_source_ids(cat,policy)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(lambda p:collect(p,previous[p['id']],policy,sources),people))
 result={'policy_version':policy['version'],'records':rows,'summary':{'faculty':len(rows),'id_lookup':sum(bool(r['author_ids']) for r in rows),'name_lookup':sum(not r['author_ids'] for r in rows),'with_published_works':sum(bool(r['research_works']) for r in rows),'published_links':sum(len(r['research_works']) for r in rows),'ai_pending_links':sum(len(r['conditional_ai_pending']) for r in rows)}}
 (OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(OUT/'faculty_ids.json').write_text(json.dumps([r['faculty_id'] for r in rows],indent=2));print(json.dumps(result['summary']))
if __name__=='__main__':main()

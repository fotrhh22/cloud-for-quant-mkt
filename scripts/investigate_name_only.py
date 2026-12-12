"""Read-only name+venue experiment. Does not update catalog or Neon."""
import collections,concurrent.futures,json
from pathlib import Path
from openalex_client import api,ROOT
from collect_openalex_research import norm,venue_for,doi
OUT=ROOT/'data/openalex_name_only';OUT.mkdir(exist_ok=True)
ALIASES={'Bill Boulding':['William Boulding'],'Srini Vijayaraghavan':['Sriniketh Vijayaraghavan'],'Bobby Zhou':['Bo Zhou'],'Jason Yujian Zhao':['Jason Zhao','Yujian Zhao']}
FIELDS='id,doi,title,publication_year,publication_date,type,primary_location,locations,authorships,is_retracted,is_pulled'
def name_matches(name,raw):
 a=norm(name).split();b=norm(raw).split()
 return bool(a and b and a[-1]==b[-1] and all(x in b for x in a[:-1]))
def run(person,source_ids,policy,baseline,oldbaseline,positive):
 fid=person['id'];file=OUT/(fid+'.json')
 if file.exists():return json.loads(file.read_text())
 variants=[person['name']]+ALIASES.get(person['name'],[]);records={};queries=[]
 for name in variants:
  cursor='*';raw={};timed=False;expected=0
  while cursor:
   d=api('works',{'filter':'raw_author_name.search:'+name+',locations.source.id:'+'|'.join(source_ids),'sort':'publication_date:desc','per_page':100,'cursor':cursor,'select':FIELDS});expected=d['meta']['count'];timed=timed or d['meta'].get('timed_out',False)
   for w in d['results']:
    raw[w['id']]=w
    authors=[a for a in w.get('authorships',[]) if name_matches(name,a.get('raw_author_name') or (a.get('author') or {}).get('display_name') or '')]
    if not authors:continue
    venue,reason=venue_for(w,policy)
    if not venue:continue
    records[w['id']]={'id':w['id'],'doi':w.get('doi'),'title':w['title'],'year':w.get('publication_year'),'venue':venue['venue_name'],'matched_variants':list(set(records.get(w['id'],{}).get('matched_variants',[])+[name])),'matched_authors':[{'name':a.get('raw_author_name') or (a.get('author') or {}).get('display_name'),'id':(a.get('author') or {}).get('id'),'institutions':[i['display_name'] for i in a.get('institutions',[])]} for a in authors]}
   nxt=d['meta'].get('next_cursor')
   if not d['results'] or not nxt:break
   if cursor==nxt:raise RuntimeError('cursor did not advance')
   cursor=nxt
  queries.append({'name':name,'expected':expected,'fetched':len(raw),'complete':len(raw)==expected and not timed,'timed_out':timed})
 exact=[w for w in records.values() if person['name'] in w['matched_variants']];current=baseline.get(fid,{});original=oldbaseline.get(fid,{})
 keys={doi(w.get('doi')) or w['id'] for w in records.values()};positives=positive.get(person['name'],[]);eligible=[w for w in positives if w.get('doi') and any((doi(w['doi'])==doi(r.get('doi'))) for r in records.values())]
 result={'faculty_id':fid,'name':person['name'],'university_id':person['university_id'],'variants':variants,'queries':queries,'complete':all(q['complete'] for q in queries),'initial_status':original.get('status'),'current_status':current.get('status'),'current_published_count':len(current.get('research_works',[])),'exact_name_count':len(exact),'expanded_name_count':len(records),'deduplicated_count':len(keys),'null_author_id_count':sum(any(a['id'] is None for a in w['matched_authors']) for w in records.values()),'multiple_author_ids':len({a['id'] for w in records.values() for a in w['matched_authors'] if a['id']}),'reference_matched_works_recovered':len(eligible),'works':list(records.values())}
 file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['name','exact_name_count','expanded_name_count','current_published_count','null_author_id_count','complete']}),flush=True);return result
if __name__=='__main__':
 people=json.loads((ROOT/'data/openalex_resolution/targets.json').read_text());cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());people += [p for p in cat['faculty'] if p['name']=='Bradley Shapiro'];policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());source_ids={s.rsplit('/',1)[-1] for v in policy['journals'] for s in v['source_ids']};source_ids.update(w['source_id'].rsplit('/',1)[-1] for p in cat['faculty'] for w in p['research_works'] if w['venue_type']=='conference' and w['source_id']);source_ids=sorted(source_ids)
 baseline={p['faculty_id']:p for p in json.loads((ROOT/'data/openalex_collection/results.json').read_text())['records']};old={p['faculty_id']:p for p in json.loads((ROOT/'data/openalex_resolution/baseline_records.json').read_text())};positive={p['name']:p['matched_works'] for p in json.loads((ROOT/'data/openalex_resolution/reverse_matches.json').read_text())}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(lambda p:run(p,source_ids,policy,baseline,old,positive),people))
 targets=rows[:20];summary={'faculty_tested':20,'control_faculty':1,'with_results_exact_name':sum(bool(r['exact_name_count']) for r in targets),'with_results_expanded_name':sum(bool(r['expanded_name_count']) for r in targets),'published_candidate_links':sum(r['expanded_name_count'] for r in targets),'all_queries_complete':all(r['complete'] for r in rows),'currently_unresolved_with_results':sum(r['current_status']!='matched' and bool(r['expanded_name_count']) for r in targets),'source_ids_used':len(source_ids),'state_changes':'none; read-only experiment'}
 (OUT/'results.json').write_text(json.dumps({'summary':summary,'records':rows},ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary),flush=True)

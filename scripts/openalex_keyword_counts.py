"""Raw OpenAlex keyword counts: one vote per unique paper and keyword ID."""
import collections

def keyword_list(work):
 seen={}
 for k in work.get('openalex_keywords') or []:
  kid=k.get('id');name=(k.get('display_name') or '').strip()
  if kid and name and kid not in seen:seen[kid]={'id':kid,'name':name}
 return list(seen.values())

def deduplicate_works(works):
 # DOI and raw Work IDs are identity aliases; names/titles never merge papers.
 parents={}
 def find(k):
  parents.setdefault(k,k)
  if parents[k]!=k:parents[k]=find(parents[k])
  return parents[k]
 def aliases(w):
  doi=(w.get('doi') or '').lower().removeprefix('https://doi.org/').removeprefix('http://doi.org/').strip()
  return (['doi:'+doi] if doi else [])+['work:'+i for i in [w.get('id')]+(w.get('raw_work_ids') or []) if i]
 for w in works:
  keys=aliases(w)
  if not keys:raise ValueError('Paper requires a DOI or Work ID')
  for k in keys[1:]:parents[find(k)]=find(keys[0])
 groups={}
 for w in works:
  key=find(aliases(w)[0])
  if key not in groups:groups[key]={**w,'openalex_keywords':[]}
  target=groups[key];existing={k['id'] for k in target['openalex_keywords']}
  for k in w.get('openalex_keywords') or []:
   if k.get('id') and (k.get('display_name') or '').strip() and k['id'] not in existing:target['openalex_keywords'].append(dict(k));existing.add(k['id'])
  if not target.get('abstract') and w.get('abstract'):target['abstract']=w['abstract']
 return list(groups.values())

def aggregate_keywords(works):
 counts=collections.Counter();names={}
 for w in deduplicate_works(works):
  for k in keyword_list(w):counts[k['id']]+=1;names.setdefault(k['id'],k['name'])
 return sorted([{'id':kid,'name':names[kid],'count':count} for kid,count in counts.items()],key=lambda k:(-k['count'],k['name'].casefold(),k['id']))

def enrich_faculty(record):
 record['research_works']=deduplicate_works(record.get('research_works',[]));record['keywords']=aggregate_keywords(record['research_works']);record['keyword_source']='openalex';record['keyword_aggregation']='unique_paper_count';return record

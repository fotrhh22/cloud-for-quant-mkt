import concurrent.futures,json
from openalex_client import api,ROOT
from collect_openalex_research import norm,institution_matches
OUT=ROOT/'data/openalex_resolution'
QUERIES={'Sanjay Dhar':'Sanjay K Dhar','John Hauser':'John R Hauser','Vishal Singh':'Vishal Singh','Bill Boulding':'William Boulding','Srini Vijayaraghavan':'Sriniketh Vijayaraghavan','Jason Yujian Zhao':'Yujian Zhao'}
def query(item):
 name,term=item;d=api('authors',{'search':term,'per_page':25});return {'name':name,'query':term,'candidates':[{'id':r['id'],'name':r['display_name'],'works_count':r['works_count'],'institutions':[x['display_name'] for x in r.get('last_known_institutions') or []],'history':sorted(set(x['institution']['display_name'] for x in r.get('affiliations') or []))} for r in d['results']]}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(query,QUERIES.items()))
 (OUT/'name_variant_candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 for r in rows:print(r['name'],[(c['id'],c['name'],c['works_count'],c['institutions'][:3]) for c in r['candidates'][:10]])

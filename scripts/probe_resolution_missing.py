import concurrent.futures,json
from openalex_client import api,ROOT,APIError
OUT=ROOT/'data/openalex_resolution';W=OUT/'work_responses'
TASKS=[('Peter Lee','doi','10.2139/ssrn.4126443'),('Srini Vijayaraghavan','search','Understanding the Value of Organic Celebrity Influence and Peer Effects Insights from the Video Game Industry'),('Yingkang Xie','search','A New Approach to the Parallel Coordinates Method for Large Data Sets'),('Yingkang Xie','search','Platform Leakage Incentive Conflicts in Two-Sided Markets'),('Guangying Chen','raw','Guangying Chen'),('John Hauser','raw','John R Hauser'),('Sanjay Dhar','raw','Sanjay Dhar'),('Vishal Singh','raw','Vishal Singh')]
def run(item):
 name,kind,term=item
 try:
  if kind=='doi':data=api('works/https://doi.org/'+term);works=[data]
  else:
   params={'per_page':50 if kind=='raw' else 3,'select':'id,doi,title,authorships,publication_year'}
   if kind=='raw':params.update({'filter':'raw_author_name.search:'+term,'sort':'publication_date:desc'})
   else:params['search']=term
   data=api('works',params);works=data['results']
  for w in works:(W/(w['id'].rsplit('/',1)[-1]+'-probe.json')).write_text(json.dumps(w,ensure_ascii=False))
  return {'name':name,'kind':kind,'count':len(works),'error':None}
 except APIError as e:return {'name':name,'kind':kind,'error':str(e)}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(run,TASKS))
 (OUT/'remaining_probes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 for r in rows:print(r,flush=True)

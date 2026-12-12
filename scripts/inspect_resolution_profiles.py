import concurrent.futures,json
from collect_openalex_research import all_works,ROOT
OUT=ROOT/'data/openalex_resolution';W=OUT/'author_works';W.mkdir(exist_ok=True)
def fetch(aid):
 works,paging=all_works(aid);file=W/(aid.rsplit('/',1)[-1]+'.json');file.write_text(json.dumps({'author_id':aid,'paging':paging,'results':works},ensure_ascii=False));return aid,len(works)
if __name__=='__main__':
 rows=json.loads((OUT/'reverse_matches.json').read_text());ids={a['id'] for r in rows for a in r['author_ids']};ids.update(['https://openalex.org/A5015534341','https://openalex.org/A5022032897'])
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  for aid,n in pool.map(fetch,sorted(ids)):print(aid,n,flush=True)

"""Collect only the 27 reviewed HTML universities; no browser, AI or DB writes.

Examples: python3 scripts/collect_html_faculty.py
          python3 scripts/collect_html_faculty.py --refresh
          python3 scripts/collect_html_faculty.py --roster --refresh
Raw evidence and extracted records are kept separately. Errors never erase a
previous successful record. Arbitrary URLs and non-HTML documents are rejected.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import gzip,hashlib,json,re,time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request,urlopen
from faculty_html.extract import extract

BASE=Path(__file__).resolve().parents[1]
AUDIT=BASE/'data/collection/2026-12-11/page_structure_audit'
OUT=BASE/'data/collection/2026-12-11/html_collection'

def read(path):return json.loads(path.read_text())
def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)

def examples(configs):
 return [{'school':c['school'],'name':c['example_name'],'url':c['example_url'],'key':f"{c['school']:02}-example"} for c in configs.values()]

def roster(configs):
 rows=read(BASE/'data/collection/2026-12-10/verification/verified_roster.json');result=[]
 overrides=read(OUT/'profile_url_overrides.json') if (OUT/'profile_url_overrides.json').exists() else []
 override_map={(r['school'],r['name']):r['url'] for r in overrides}
 for r in rows:
  if r['school'] not in configs:continue
  url=override_map.get((r['school'],r['name'])) or r.get('profile_url') or r['current_appointment']['url']
  # Keep unresolved directory links visible as failed identity checks, never invent slugs.
  result.append({'school':r['school'],'name':r['name'],'url':url,
   'key':f"{r['school']:02}-"+hashlib.sha256(r['name'].encode()).hexdigest()[:12]})
 return result

def collect(row,config,refresh):
 key=row['key'];raw=OUT/'raw'/f'{key}.html.gz'; meta=OUT/'raw'/f'{key}.json'; target=OUT/'profiles'/f'{key}.json'
 checked=datetime.now(timezone.utc).isoformat()
 status={'key':key,**row,'checked_at':checked}
 attempt_file=OUT/'attempts'/f'{key}.json'
 if not refresh and not raw.exists() and attempt_file.exists():return read(attempt_file)
 try:
  host=urlparse(row['url']).hostname
  allowed=urlparse(config['example_url']).hostname
  if host!=allowed:raise ValueError(f'Host outside reviewed adapter: {host} != {allowed}')
  if refresh:
   old=read(meta) if meta.exists() else {}
   headers={'User-Agent':'QuantMarketingResearch/0.2 (public academic profile collection)','Accept':'text/html,application/xhtml+xml'}
   if old.get('etag'):headers['If-None-Match']=old['etag']
   if old.get('last_modified'):headers['If-Modified-Since']=old['last_modified']
   response=None
   for attempt in range(3):
    try:response=urlopen(Request(row['url'],headers=headers),timeout=20);break
    except HTTPError as e:
     if e.code==304 and raw.exists():break
     if e.code not in {429,500,502,503,504} or attempt==2:raise
     time.sleep(1+attempt)
   if response:
    with response:
     if urlparse(response.url).hostname!=host:raise ValueError('Cross-host redirect needs review')
     if 'html' not in response.headers.get('Content-Type',''):raise ValueError('Response is not HTML')
     data=response.read(2_000_001)
     if len(data)>2_000_000:raise ValueError('Response exceeds 2 MB')
     encoding=response.headers.get_content_charset() or 'utf-8'
     raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(gzip.compress(data))
     save(meta,{'url':response.url,'http_status':response.status,'encoding':encoding,'fetched_at':checked,'request_url':row['url'],
      'etag':response.headers.get('ETag'),'last_modified':response.headers.get('Last-Modified')})
  elif not raw.exists():
   source=AUDIT/f"{row['school']:02}.html.gz"
   if not key.endswith('-example'):raise ValueError('No cached page; run with --refresh')
   data=gzip.decompress(source.read_bytes());ob=read(AUDIT/f"{row['school']:02}.json")
   raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(gzip.compress(data))
   save(meta,{'url':row['url'],'http_status':ob.get('http_status'),'encoding':'utf-8','fetched_at':ob.get('checked_at'),'cache_source':str(source.relative_to(BASE))})
  data=gzip.decompress(raw.read_bytes());metadata=read(meta)
  result=extract(data.decode(metadata.get('encoding') or 'utf-8',errors='replace'),config,row['name'],row['url'])
  result.update(key=key,checked_at=checked,fetched_at=metadata.get('fetched_at'),html_sha256=hashlib.sha256(data).hexdigest(),
   evidence_file=str(raw.relative_to(BASE)),adapter_version=1)
  status.update(status=result['extraction_status'],identity_confirmed=result['identity_confirmed'],issues=result['issues'],
   fields={k:bool(result.get(k)) for k in ['about','education','education_mentions_in_about','research_interests','faculty_keywords','works','photo_urls','title_candidates_raw']},
   works_count=len(result['works']),http_status=metadata.get('http_status'),record_file=str(target.relative_to(BASE)))
  # Preserve a previously successful extraction if the latest page becomes a shell.
  if not result['identity_confirmed'] and target.exists():status['previous_record_preserved']=True
  else:save(target,result)
 except Exception as e:
  status.update(status='failed',error=str(e),http_status=getattr(e,'code',None),previous_record_preserved=target.exists())
 save(attempt_file,status)
 return status

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--refresh',action='store_true');parser.add_argument('--roster',action='store_true');parser.add_argument('--school',type=int);args=parser.parse_args()
 configs={c['school']:c for c in map(read,sorted((BASE/'scripts/faculty_html/schools').glob('*.json')))}
 if args.school:configs={k:v for k,v in configs.items() if k==args.school}
 if not configs:parser.error('School is not one of the 27 HTML adapters')
 rows=roster(configs) if args.roster else examples(configs)
 with ThreadPoolExecutor(max_workers=2) as pool:
  results=list(pool.map(lambda r:collect(r,configs[r['school']],args.refresh),rows))
 label='roster' if args.roster else 'examples'
 summary={'scope':label,'checked_at':datetime.now(timezone.utc).isoformat(),'schools':len(configs),'profiles':len(rows),
  'identity_confirmed':sum(r.get('identity_confirmed',False) for r in results),'failed':sum(r['status']=='failed' for r in results),
  'needs_review':sum(r['status']=='needs_review' for r in results),
  'education_evidence_profiles':sum(r.get('fields',{}).get('education',False) or r.get('fields',{}).get('education_mentions_in_about',False) for r in results),
  'field_counts':{k:sum(r.get('fields',{}).get(k,False) for r in results) for k in ['about','education','education_mentions_in_about','research_interests','faculty_keywords','works','photo_urls','title_candidates_raw']},'results':results}
 suffix=f'_{args.school:02}' if args.school else ''
 save(OUT/f'{label}{suffix}_report.json',summary)
 print(json.dumps({k:v for k,v in summary.items() if k!='results'},ensure_ascii=False,indent=2))
 for r in results:
  if label=='examples':print(r['school'],r['name'],r['status'],r.get('fields',{}),r.get('works_count'),r.get('error',''))
if __name__=='__main__':main()

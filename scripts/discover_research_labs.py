"""Bounded bottom-up discovery of research organizations from an existing public roster.
No PDFs/images, LLM calls or database writes. Candidate links are NOT memberships.
"""
import argparse,concurrent.futures,gzip,hashlib,json,re,threading,time,unicodedata
from datetime import datetime,timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlparse,urlunparse
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/lab_discovery'
ORG=re.compile(r'\b(?:labs?|laborator(?:y|ies)|cent(?:er|re)s?|institut(?:e|es)|initiatives?|research\s+groups?)\b|(?:research[-_/]?(?:centers?|labs?|institutes?))',re.I)
IGNORE=re.compile(r'career|placement|health center|help center|student center|recreation|writing center|copyright|accessibility|alumni|emergency|admissions|library|libraries|technology services|language center|media center',re.I)
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.hidden=0;self.link=None;self.links=[];self.parts=[];self.title=[];self.in_title=False
 def handle_starttag(self,t,a):
  a=dict(a)
  if t in ('script','style','noscript','svg'):self.hidden+=1
  if t=='title':self.in_title=True
  if t=='a' and a.get('href'):self.link=[a['href'],[]]
  if t in ('p','div','br','li','h1','h2','h3','h4','section'):self.parts.append('\n')
 def handle_endtag(self,t):
  if t in ('script','style','noscript','svg'):self.hidden=max(0,self.hidden-1)
  if t=='title':self.in_title=False
  if t=='a' and self.link:self.links.append({'href':self.link[0],'text':' '.join(self.link[1])});self.link=None
  if t in ('p','div','li','h1','h2','h3','h4','section'):self.parts.append('\n')
 def handle_data(self,d):
  if self.hidden:return
  d=re.sub(r'\s+',' ',d).strip()
  if not d:return
  self.parts.append(d+' ')
  if self.link:self.link[1].append(d)
  if self.in_title:self.title.append(d)
def canonical(u):
 p=urlparse(u)
 return urlunparse((p.scheme.lower(),p.netloc.lower(),p.path.rstrip('/') or '/',p.params,p.query,''))
locks={};lock=threading.Lock();last={}
def fetch(url,refresh=False):
 (OUT/'pages').mkdir(parents=True,exist_ok=True)
 key=hashlib.sha256(url.encode()).hexdigest();dest=OUT/'pages'/f'{key}.json.gz'
 if dest.exists() and not refresh:
  with gzip.open(dest,'rt') as f:return json.load(f)
 host=urlparse(url).netloc
 with lock:gate=locks.setdefault(host,threading.Lock())
 record={'requested_url':url,'checked_at':datetime.now(timezone.utc).isoformat()}
 try:
  with gate:
   pause=.25-(time.monotonic()-last.get(host,0))
   if pause>0:time.sleep(pause)
   try:
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; QuantMarketingResearch/1.0)'}),timeout=9) as r:
     content_type=r.headers.get('Content-Type','');record.update(status=r.status,url=r.url,content_type=content_type)
     if not any(t in content_type for t in ['html','text/plain']):raise ValueError('not_public_html')
     raw=r.read(3_000_001)
     if len(raw)>3_000_000:raise ValueError('page_too_large')
     html=raw.decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
   finally:last[host]=time.monotonic()
  p=Page();p.feed(html);text=re.sub(r'[ \t]+',' ',''.join(p.parts));text=re.sub(r'\n\s*\n+','\n',text).strip()
  links=[];seen=set()
  for a in p.links:
   u=urljoin(record['url'],a['href'])
   if not u.startswith(('https://','http://')):continue
   u=canonical(u)
   if u not in seen:links.append({'url':u,'text':a['text'].strip()[:300]});seen.add(u)
  excerpts=[]
  for m in ORG.finditer(text):
   snippet=text[max(0,m.start()-180):m.end()+260].strip()
   if snippet not in excerpts:excerpts.append(snippet)
   if len(excerpts)>=60:break
  record.update(title=' '.join(p.title),text=text[:100000],text_truncated=len(text)>100000,links=links,org_excerpts=excerpts,bytes=len(raw),success=True)
 except Exception as e:record.update(success=False,error_type=type(e).__name__,error=str(e)[:180])
 with gzip.open(dest,'wt') as f:json.dump(record,f,ensure_ascii=False)
 return record
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=10);ap.add_argument('--refresh',action='store_true');ap.add_argument('--roster',type=Path,default=OUT/'roster.json');args=ap.parse_args()
 if args.workers<1:ap.error('--workers must be positive')
 roster=json.loads(args.roster.read_text());tasks={}
 for f in roster:
  for kind in ['official_profile_url','personal_website']:
   u=f.get(kind)
   if u and u.startswith(('https://','http://')):tasks.setdefault(canonical(u),[]).append({'faculty_id':f['id'],'faculty_name':f['name'],'university_id':f['university_id'],'kind':kind})
 report=[];candidates={}
 def run(u):return u,fetch(u,args.refresh)
 with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
  grouped={}
  for u in tasks:grouped.setdefault(urlparse(u).netloc,[]).append(u)
  schedule=[]
  while any(grouped.values()):
   for queue in grouped.values():
    if queue:schedule.append(queue.pop(0))
  futures=[pool.submit(run,u) for u in schedule]
  for i,future in enumerate(concurrent.futures.as_completed(futures),1):
   u,r=future.result()
   row={k:r.get(k) for k in ['requested_url','url','status','success','error_type','error','title','checked_at']};row['faculty']=tasks[u];row['org_excerpts']=r.get('org_excerpts',[]);report.append(row)
   for a in r.get('links',[]):
    if not ORG.search(a['text']+' '+a['url']) or IGNORE.search(a['text']):continue
    if re.search(r'\.(pdf|png|jpe?g|zip|docx?)(?:\?|$)',a['url'],re.I):continue
    c=candidates.setdefault(a['url'],{'url':a['url'],'labels':[],'discovered_from':[]})
    if a['text'] and a['text'] not in c['labels']:c['labels'].append(a['text'])
    c['discovered_from'].append({'source_url':u,'faculty':tasks[u]})
   if i%50==0:print(json.dumps({'checked':i,'total':len(tasks),'success':sum(bool(x['success']) for x in report),'candidate_urls':len(candidates)}),flush=True)
 (OUT/'profile_crawl.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');(OUT/'candidate_links.json').write_text(json.dumps(list(candidates.values()),ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'checked':len(report),'faculty':len(roster),'success':sum(bool(x['success']) for x in report),'candidate_urls':len(candidates)}),flush=True)
if __name__=='__main__':main()

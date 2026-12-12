"""Bounded public HTML discovery of CV URLs, no PDFs/images/AI/DB writes."""
import concurrent.futures,gzip,hashlib,json,re
from pathlib import Path
from urllib.parse import urljoin,urlparse
from urllib.request import Request,urlopen
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1];ROOT=BASE/'data/collection/2026-12-11/cv_supplement'
ROOT.mkdir(exist_ok=True);(ROOT/'html').mkdir(exist_ok=True)
PAT=re.compile(r'\bc\.?\s*v\.?\b|curriculum\s+vitae|\bvitae?\b|\bresume\b',re.I)
URLPAT=re.compile(r'(?:[/_.-]cv(?:[/_.?\-]|$)|/faculty/vita/|DownloadCv|curriculum.?vitae|resume\.pdf|vitae\.pdf)',re.I)
def fetch(url):
 key=hashlib.sha256(url.encode()).hexdigest()[:20];path=ROOT/'html'/f'{key}.html.gz';meta=ROOT/'html'/f'{key}.json'
 if path.exists() and meta.exists():return gzip.decompress(path.read_bytes()).decode(errors='replace'),json.loads(meta.read_text())
 with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; AcademicProfileResearch/0.3)','Accept':'text/html,application/xhtml+xml'}),timeout=15) as r:
  if 'html' not in r.headers.get('Content-Type',''):raise ValueError('Not HTML; binary document not downloaded')
  data=r.read(1_500_001)
  if len(data)>1_500_000:raise ValueError('HTML exceeds 1.5 MB')
  m={'requested_url':url,'final_url':r.url,'status':r.status,'evidence_file':str(path.relative_to(BASE))};path.write_bytes(gzip.compress(data));meta.write_text(json.dumps(m)+'\n');return data.decode(r.headers.get_content_charset() or 'utf-8',errors='replace'),m

def discover(task):
 out={'school':task['school'],'name':task['name'],'url':task['url'],'cv_candidates':[],'followups':[]}
 try:
  html,meta=fetch(task['url']);out.update(meta);root=DOM(html).root
  # Google Sites exposes ordinary outbound anchors in the HTML too.
  for a in root.select('a'):
   href=(a.attrs.get('href') or '').strip();label=' '.join([a.text(),a.attrs.get('title') or '',a.attrs.get('aria-label') or '']).strip();u=urljoin(meta['final_url'],href)
   if not href or href=='#' or urlparse(u).scheme not in {'http','https'}:continue
   if re.search(r'\.(?:jpg|jpeg|png|webp|gif|svg)(?:\?|$)',u,re.I):continue
   if re.search(r'resume[- ]reviews?|resume[- ]workshops?|career[- ]coaches',label+' '+u,re.I):continue
   if PAT.search(label) or URLPAT.search(u):
    item={'url':u,'label':label[:120],'source_url':meta['final_url']}
    if item not in out['cv_candidates']:out['cv_candidates'].append(item)
   if re.fullmatch(r'about(?: me)?|bio(?:graphy)?|resources|curriculum|academic',label,re.I) and urlparse(u).hostname==urlparse(meta['final_url']).hostname:out['followups'].append(u)
  out['page_title']=(root.select('title') or [root])[0].text()[:150]
 except Exception as e:out['error']=str(e)
 return out

def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('manifest');ap.add_argument('output');args=ap.parse_args()
 tasks=json.loads(Path(args.manifest).read_text())
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(discover,tasks))
 Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'pages':len(results),'with_cv_candidates':sum(bool(r['cv_candidates']) for r in results),'errors':sum('error' in r for r in results)}))
if __name__=='__main__':main()

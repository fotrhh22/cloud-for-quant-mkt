"""Bounded, resumable CV downloads and text extraction. No LLM calls or paper downloads."""
import logging
logging.getLogger("pypdf").setLevel(logging.CRITICAL)
import argparse,concurrent.futures,gzip,hashlib,json,re,subprocess,zipfile
from pathlib import Path
from urllib.parse import urlparse,parse_qs,urlencode,urlunparse,urljoin
from faculty_html.dom import DOM
from pypdf import PdfReader
from docx import Document
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'data/education_collection';DOC=OUT/'documents';ATT=OUT/'attempts'
for p in [DOC,ATT]:p.mkdir(parents=True,exist_ok=True)

def save(path,value):
 temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temp.replace(path)
def download_url(url):
 u=urlparse(url);q=parse_qs(u.query)
 if u.hostname and u.hostname.endswith('dropbox.com'):q['dl']=['1'];return urlunparse(u._replace(query=urlencode(q,doseq=True)))
 m=re.search(r'/file/d/([^/]+)',u.path)
 if u.hostname=='drive.google.com' and m:return 'https://drive.google.com/uc?export=download&id='+m[1]
 return url

def fetch(url,key,pass_no=0):
 target=DOC/f'{key}-{pass_no}.part';headers=DOC/f'{key}-{pass_no}.headers'
 r=subprocess.run(['curl','--fail','--location','--silent','--show-error','--connect-timeout','8','--max-time','25','--max-filesize','6291456','--user-agent','Mozilla/5.0 (compatible; AcademicCVEducation/1.0)','--dump-header',str(headers),'--output',str(target),download_url(url)],capture_output=True,text=True,timeout=30)
 if r.returncode:
  target.unlink(missing_ok=True);raise RuntimeError('download_failed: '+r.stderr.strip()[:160])
 b=target.read_bytes();headers.unlink(missing_ok=True)
 if len(b)>6291456:target.unlink();raise RuntimeError('CV exceeds 6 MB limit')
 if b.lstrip().startswith(b'%PDF'):kind='pdf'
 elif b.startswith(b'PK') and zipfile.is_zipfile(target):kind='docx'
 elif b.startswith(bytes.fromhex('d0cf11e0')):kind='doc'
 else:kind='html'
 dest=DOC/f'{key}-{pass_no}.{kind}';target.replace(dest)
 return dest,kind

def collect(row,refresh=False):
 ident=row['id'];attempt=ATT/f'{ident}.json'
 if attempt.exists() and not refresh:return json.loads(attempt.read_text())
 url=row['assets']['cv']['url'] if row['assets']['cv'] else None
 result={'faculty_id':ident,'name':row['name'],'university_order':row['university_order'],'cv_url':url,'status':'no_cv_link','pages':[]}
 if not url:save(attempt,result);return result
 try:
  file,kind=fetch(url,ident);source=url
  if kind=='html':
   body=file.read_text(errors='replace');dom=DOM(body).root;links=[]
   for a in dom.select('a'):
    href=a.attrs.get('href') or '';label=a.text()
    if re.search(r'\bc\.?\s*v\.?\b|curriculum\s+vitae|\bvita\b|download',label,re.I) and ('.pdf' in href.lower() or 'dropbox.com/' in href or 'drive.google.com/' in href):links.append(urljoin(url,href))
   for a in dom.select('iframe'):
    href=a.attrs.get('src') or ''
    if 'drive.google.com/file/d/' in href:links.append(href)
   # One explicit CV target from the page, not a general website crawl.
   if links:
    try:file,kind=fetch(links[0],ident,1);source=links[0]
    except Exception:pass
  if kind=='pdf':
   reader=PdfReader(file);pages=[]
   for i,page in enumerate(reader.pages[:6]):
    try:t=page.extract_text(extraction_mode='layout') or ''
    except Exception:t=page.extract_text() or ''
    pages.append({'page':i+1,'text':t})
   result['document_page_count']=len(reader.pages)
  elif kind=='docx':
   doc=Document(file);text='\n'.join([p.text for p in doc.paragraphs]+[' | '.join(c.text for c in r.cells) for table in doc.tables for r in table.rows]);pages=[{'page':None,'text':text}]
  elif kind=='doc':
   run=subprocess.run(['textutil','-convert','txt','-stdout',str(file)],capture_output=True,text=True,timeout=20);pages=[{'page':None,'text':run.stdout}]
  else:
   dom=DOM(file.read_text(errors='replace')).root;mains=[n for n in dom.select('main')+dom.select('article') if n.text()];node=mains[0] if mains else (dom.select('body') or [dom])[0]
   text='\n'.join(n.text() for n in node.walk() if n.tag in ['h1','h2','h3','h4','p','li'] and n.text());pages=[{'page':None,'text':text}]
  chars=sum(len(p['text'].strip()) for p in pages)
  if chars<100:raise RuntimeError('no_extractable_text; scanned or access-blocked document')
  result.update(status='text_extracted',document_file=str(file.relative_to(BASE)),document_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),resolved_cv_url=source,format=kind,text_chars=chars,pages=pages)
 except Exception as e:result.update(status='failed',error=str(e)[:250])
 save(attempt,result);return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--refresh',action='store_true');ap.add_argument('--limit',type=int);args=ap.parse_args()
 rows=json.loads((BASE/'data/faculty_catalog.json').read_text())['faculty'];rows=rows[:args.limit] if args.limit else rows
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  futures=[pool.submit(collect,r,args.refresh) for r in rows]
  for future in concurrent.futures.as_completed(futures):
   results.append(future.result())
   if len(results)%20==0:save(OUT/'download_progress.json',{'processed':len(results),'target':len(rows),'text_extracted':sum(r['status']=='text_extracted' for r in results),'failed':sum(r['status']=='failed' for r in results)})
 counts={s:sum(r['status']==s for r in results) for s in ['text_extracted','failed','no_cv_link']}
 report={'target':len(rows),**counts,'download_bytes':sum(p.stat().st_size for p in DOC.iterdir() if p.suffix in ['.pdf','.doc','.docx','.html'])};save(OUT/'download_report.json',report);print(json.dumps(report))
if __name__=='__main__':main()

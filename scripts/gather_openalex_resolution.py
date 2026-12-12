import concurrent.futures,gzip,json,logging,re,subprocess
from pathlib import Path
from pypdf import PdfReader
from faculty_html.dom import DOM
logging.getLogger('pypdf').setLevel(logging.CRITICAL)
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/openalex_resolution';E=OUT/'evidence';E.mkdir(exist_ok=True)
def fetch(row):
 fid=row['id'];docs=[];a=ROOT/'data/education_collection/attempts'/f'{fid}.json';cv=json.loads(a.read_text()) if a.exists() else {}
 if cv.get('document_file') and cv.get('format')=='pdf':
  path=ROOT/cv['document_file'];pages=[]
  try:
   reader=PdfReader(path)
   for i,p in enumerate(reader.pages):pages.append({'page':i+1,'text':p.extract_text() or ''})
   target=E/f'{fid}-cv.json';target.write_text(json.dumps({'url':cv.get('resolved_cv_url') or cv.get('cv_url'),'source_file':cv['document_file'],'pages':pages},ensure_ascii=False,indent=2));docs.append(str(target.relative_to(ROOT)))
  except Exception:pass
 for label,url in [('official',row.get('official_profile_url')),('personal',(row['assets'].get('personal_website') or {}).get('url'))]:
  if not url:continue
  target=E/f'{fid}-{label}.json'
  if target.exists():docs.append(str(target.relative_to(ROOT)));continue
  result=subprocess.run(['curl','-L','--silent','--show-error','--connect-timeout','8','--max-time','25','--max-filesize','3000000','-A','Mozilla/5.0',url],capture_output=True)
  if result.returncode:continue
  html=result.stdout.decode(errors='replace');dom=DOM(html).root
  for n in list(dom.walk()):
   if n.tag in ['script','style','nav','footer','header']:n.children=[]
  text=dom.text();links=[{'text':n.text(),'url':n.attrs.get('href','')} for n in dom.select('a') if n.attrs.get('href')]
  gz=E/f'{fid}-{label}.html.gz';gz.write_bytes(gzip.compress(result.stdout));target.write_text(json.dumps({'url':url,'text':text,'links':links,'raw_html_file':str(gz.relative_to(ROOT))},ensure_ascii=False,indent=2));docs.append(str(target.relative_to(ROOT)))
 return {'faculty_id':fid,'name':row['name'],'files':docs}
def main():
 results=json.loads((ROOT/'data/openalex_collection/results.json').read_text());ids={r['faculty_id'] for r in results['records'] if r['status']!='matched'};cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());people=[r for r in cat['faculty'] if r['id'] in ids];(OUT/'targets.json').write_text(json.dumps(people,ensure_ascii=False,indent=2))
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,people))
 (OUT/'evidence_index.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps({'faculty':len(rows),'evidence_files':sum(len(r['files']) for r in rows)}))
if __name__=='__main__':main()

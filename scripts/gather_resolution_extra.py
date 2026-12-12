import concurrent.futures,gzip,hashlib,json,logging,subprocess
from pathlib import Path
from pypdf import PdfReader
from faculty_html.dom import DOM
from openalex_client import ROOT
logging.getLogger('pypdf').setLevel(logging.CRITICAL)
OUT=ROOT/'data/openalex_resolution';E=OUT/'evidence';A=OUT/'additional_evidence'
SOURCES={
'Shunyuan Zhang':['https://www.hbs.edu/faculty/Profile%20Files/CV_Shunyuan%20Zhang_2025July_e2cf4cb2-1fc6-48dc-818a-82ea6a7f4595.pdf'],
'Weiqing Zhang':['https://weiqingzhangmkt.github.io/research/'],
'Qiaochu Wang':['https://sites.google.com/view/qiaochuwang/research'],
'Ying Xie':['https://profiles.utdallas.edu/ying.xie','https://bpb-us-e2.wpmucdn.com/sites.utdallas.edu/dist/8/1090/files/2021/08/cv_ying_xie.pdf'],
'Srini Vijayaraghavan':['https://sites.google.com/view/druttara/research'],
'Behnam Mohammadi':['https://www.alphaxiv.org/@behnam-mohammadi','https://www.andrew.cmu.edu/user/derdenge/Derdenger_CV.pdf'],
'Peter Lee':['https://research.tilburguniversity.edu/en/publications/artificial-intelligence-applications-to-customer-feedback-researc/','https://papers.ssrn.com/abstract=4126443'],
'Bingqing Li':['https://sites.google.com/view/shanewang/ph-d-students','https://marketing.pamplin.vt.edu/marketing-monthly/2025-02.html'],
}
def fetch(task):
 name,url=task;fid=next(r['id'] for r in json.loads((OUT/'targets.json').read_text()) if r['name']==name);key=hashlib.sha256(url.encode()).hexdigest()[:12];file=E/f'{fid}-extra-{key}.json'
 if file.exists():return fid,json.loads(file.read_text())
 r=subprocess.run(['curl','-L','--silent','--show-error','--connect-timeout','8','--max-time','30','--max-filesize','4000000','-A','Mozilla/5.0',url],capture_output=True)
 if r.returncode:return fid,None
 if r.stdout.startswith(b'%PDF'):
  pdf=file.with_suffix('.pdf');pdf.write_bytes(r.stdout);reader=PdfReader(pdf);text='\n'.join(p.extract_text() or '' for p in reader.pages);raw=str(pdf.relative_to(ROOT))
 else:
  dom=DOM(r.stdout.decode(errors='replace')).root
  for n in list(dom.walk()):
   if n.tag in ['script','style','nav','footer','header']:n.children=[]
  text=dom.text();gz=file.with_suffix('.html.gz');gz.write_bytes(gzip.compress(r.stdout));raw=str(gz.relative_to(ROOT))
 d={'url':url,'text':text,'raw_file':raw};file.write_text(json.dumps(d,ensure_ascii=False,indent=2));return fid,d
if __name__=='__main__':
 records={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for fid,d in pool.map(fetch,[(name,url) for name,urls in SOURCES.items() for url in urls]):
   if d:records.setdefault(fid,[]).append(d)
 for fid,docs in records.items():
  file=A/(fid+'.json');old=json.loads(file.read_text()) if file.exists() else [];byurl={d['url']:d for d in old};byurl.update({d['url']:d for d in docs});file.write_text(json.dumps(list(byurl.values()),ensure_ascii=False,indent=2))
 print('additional source documents',sum(len(v) for v in records.values()))

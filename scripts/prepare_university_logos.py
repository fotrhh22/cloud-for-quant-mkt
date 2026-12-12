"""Select university/school brand assets from already saved official HTML.
Only logo/icon URLs are requested; faculty pages are never fetched.
"""
import base64,concurrent.futures,gzip,hashlib,json,re,subprocess
from pathlib import Path
from urllib.parse import urljoin,urlparse
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'public/university-logos';OUT.mkdir(parents=True,exist_ok=True)
REG=json.loads((BASE/'data/faculty_directory_sources.json').read_text())['records']
def candidates(s):
 items=[]
 f=BASE/f"data/collection/2026-12-10/directories/{s:02}.json"
 if f.exists():
  d=json.loads(f.read_text());items += [(i.get('src',''),i.get('alt',''),d.get('final_url') or d['url']) for i in d.get('images',[])]
 f=BASE/f"data/collection/2026-12-11/page_structure_audit/{s:02}.html.gz"
 meta=BASE/f"data/collection/2026-12-11/page_structure_audit/{s:02}.json"
 if f.exists():
  d=json.loads(meta.read_text());url=d.get('final_url') or d['url'];root=DOM(gzip.decompress(f.read_bytes()).decode(errors='replace')).root
  items += [(n.attrs.get('src') or n.attrs.get('data-src') or '',n.attrs.get('alt',''),url) for n in root.select('img')]
  items += [(n.attrs.get('href',''),'official favicon',url) for n in root.select('link') if 'icon' in (n.attrs.get('rel') or '')]
 result=[]
 for src,alt,page in items:
  src=src or '';alt=alt or ''
  if not src or re.search(r'aacsb|facebook|linkedin|youtube|instagram|twitter|weibo|analytics|weixin|we-chat|tiktok|cookie|feedburner|foster merch',alt+' '+src[:300],re.I):continue
  score=8*bool(re.search('logo|wordmark|shield|monogram',alt+' '+src[:300],re.I)) + 3*bool(re.search('business|school|university|college|kellogg|haas|sloan',alt,re.I))-5*bool(re.search('white|reverse',src[:300],re.I))
  if alt=='official favicon':score=1
  if score<8 and alt!='official favicon':continue
  result.append((score,src if src.startswith('data:image/') else urljoin(page,src.strip()),alt,page))
 return sorted(result,key=lambda x:x[0],reverse=True)
def get_logo(row):
 s=row['scope_order'];existing=BASE/'data/university_logos.json'
 if existing.exists():
  old=next((r for r in json.loads(existing.read_text()) if r['school']==s),None)
  if old and (BASE/'public'/old['local_url'].lstrip('/')).exists():return old
 cs=candidates(s);seen=set()
 host=urlparse(row['url']).hostname
 # A final generic icon service is used only for a school lacking a downloadable official asset.
 cs += [(0,f'https://www.google.com/s2/favicons?domain={host}&sz=128','favicon fallback',row['url'])]
 for score,url,alt,source in cs[:5]+cs[-1:]:
  if url in seen:continue
  seen.add(url);tmp=OUT/f'.u{s}.tmp'
  try:
   if url.startswith('data:image/'):
    mime,encoded=url.split(',',1);data=base64.b64decode(encoded) if ';base64' in mime else encoded.encode()
   else:
    r=subprocess.run(['curl','--fail','--location','--silent','--show-error','--max-time','12','--max-filesize','500000','--output',str(tmp),url],capture_output=True,timeout=15)
    if r.returncode:continue
    data=tmp.read_bytes()
   if len(data)>500000 or len(data)<30:continue
   if b'<svg' in data[:1000]:
    text=data.decode(errors='strict')
    if re.search(r'<script|<foreignObject|onload\s*=|onerror\s*=|javascript:',text,re.I):continue
    ext='svg'
   elif data.startswith(b'\x89PNG'):ext='png'
   elif data.startswith(b'\xff\xd8'):ext='jpg'
   elif data.startswith(b'RIFF') and b'WEBP' in data[:15]:ext='webp'
   elif data.startswith(b'\x00\x00\x01\x00'):ext='ico'
   elif data.startswith(b'GIF8'):ext='gif'
   else:continue
   path=OUT/f'u{s}.{ext}';path.write_bytes(data)
   return {'school':s,'local_url':f'/university-logos/u{s}.{ext}','source_url':url if not url.startswith('data:') else source,'source_page':source,'alt':alt,'kind':'favicon' if score<=1 else 'official_brand_asset','dark_background':bool(re.search('white|reverse',url,re.I)),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'status':'downloaded'}
  except Exception:continue
  finally:tmp.unlink(missing_ok=True)
 return {'school':s,'local_url':None,'source_page':row['url'],'status':'missing'}
def main():
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:records=list(pool.map(get_logo,REG))
 (BASE/'data/university_logos.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'logos':sum(bool(r.get('local_url')) for r in records),'missing':[r['school'] for r in records if not r.get('local_url')],'bytes':sum(r.get('bytes',0) for r in records)}))
if __name__=='__main__':main()

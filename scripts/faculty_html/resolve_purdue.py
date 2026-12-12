"""Resolve roster directory references using observed, public directory pagination."""
import gzip,json,re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request,urlopen
from .dom import DOM

BASE=Path(__file__).resolve().parents[2]
ROOT=BASE/'data/collection/2026-12-11/html_collection'
URL='https://business.purdue.edu/directory/view.php?pn=7&search='

def main():
 root=DOM(gzip.decompress((ROOT/'raw/purdue-directory.html.gz').read_bytes()).decode()).root
 urls=sorted({urljoin(URL,a.attrs['href']) for a in root.select('a') if 'pn=' in (a.attrs.get('href') or '')})
 def fetch(item):
  i,url=item;path=ROOT/'raw'/f'purdue-directory-page-{i}.html.gz'
  if path.exists():return url,gzip.decompress(path.read_bytes()).decode()
  with urlopen(Request(url,headers={'User-Agent':'QuantMarketingResearch/0.2'}),timeout=20) as response:
   data=response.read(2_000_000);path.write_bytes(gzip.compress(data));return url,data.decode()
 pages=[(URL,gzip.decompress((ROOT/'raw/purdue-directory.html.gz').read_bytes()).decode())]
 with ThreadPoolExecutor(max_workers=2) as pool:pages+=list(pool.map(fetch,enumerate(urls)))
 faculty=[r for r in json.loads((BASE/'data/collection/2026-12-10/verification/verified_roster.json').read_text()) if r['school']==25]
 result=[]
 for person in faculty:
  words=re.findall('[a-z]+',person['name'].lower());hits={}
  for source,html in pages:
   dom=DOM(html).root
   for tr in dom.select('tr'):
    t=tr.text();tokens=re.findall('[a-z]+',t.lower())
    if len(t)>700 or words[-1] not in tokens or not any(w in tokens for w in words[:-1]):continue
    for a in tr.select('a'):
     href=a.attrs.get('href') or ''
     if 'bio.php?username=' in href:hits[urljoin(source,href)]={'url':urljoin(source,href),'source_url':source,'evidence':t}
  if len(hits)==1:result.append({'school':25,'name':person['name'],**next(iter(hits.values()))})
  else:print('Unresolved',person['name'],len(hits))
 path=ROOT/'profile_url_overrides.json';path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print('Official profile links resolved:',len(result))
if __name__=='__main__':main()

"""Count CV URLs in saved HTML only; no downloads or network requests."""
import gzip,json,re
from pathlib import Path
from urllib.parse import urljoin,urlparse
from collections import defaultdict
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'data/collection/2026-12-11/html_collection'

def main():
 report=json.loads((ROOT/'roster_report.json').read_text());found=[];missing=[];groups=defaultdict(lambda:{'total':0,'with_cv_link':0,'profile_fetch_failed':0})
 for row in report['results']:
  group=groups[row['school']];group['total']+=1
  if row['status']=='failed':
   group['profile_fetch_failed']+=1;missing.append({'school':row['school'],'name':row['name'],'reason':'profile_fetch_failed'});continue
  root=DOM(gzip.decompress((ROOT/f"raw/{row['key']}.html.gz").read_bytes()).decode(errors='replace')).root
  links={}
  for a in root.select('a'):
   href=(a.attrs.get('href') or '').strip();url=urljoin(row['url'],href)
   if not href or href=='#' or urlparse(url).scheme not in {'http','https'}:continue
   if re.search(r'\.(?:jpg|jpeg|png|webp|svg|gif)(?:\?|$)',url,re.I):continue
   label=' '.join([a.text(),a.attrs.get('title') or '',a.attrs.get('aria-label') or ''])
   label_match=re.search(r'\bC\.?\s*V\.?\b|curriculum\s+vitae|\bvitae?\b|\bresume\b',label,re.I)
   url_match=re.search(r'(?:[/_.-]cv(?:[/_.?\-]|$)|/faculty/vita/|DownloadCv|curriculum.?vitae|resume\.pdf|vitae\.pdf)',href,re.I)
   if not(label_match or url_match):continue
   if re.search(r'resume[- ]reviews?|resume[- ]workshops?|career[- ]coaches',label+' '+href,re.I):continue
   links[url]={'url':url,'label':label.strip(),'match_basis':'label_or_accessibility_text' if label_match else 'cv_url_pattern'}
  if links:
   group['with_cv_link']+=1;found.append({'school':row['school'],'name':row['name'],'source_url':row['url'],'cv_links':list(links.values())})
  else:missing.append({'school':row['school'],'name':row['name'],'reason':'no_cv_link_identified_in_saved_html'})
 total=len(report['results']);count=len(found)
 output={'scope':'27 HTML universities; saved HTML only; direct CV links, not PDF download success','total':total,'with_cv_link':count,'coverage_percent':round(100*count/total,1),'missing':missing,'found':found,'schools':[{'school':s,**g} for s,g in sorted(groups.items())]}
 (ROOT/'cv_coverage.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'total':total,'with_cv_link':count,'coverage_percent':output['coverage_percent'],'missing':len(missing),'schools':output['schools']},ensure_ascii=False))
if __name__=='__main__':main()

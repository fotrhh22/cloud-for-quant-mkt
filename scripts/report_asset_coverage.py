"""Combine saved profile links and reviewed search discoveries; no network calls."""
import gzip,json,re
from pathlib import Path
from urllib.parse import urljoin,urlparse,urldefrag
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1];ROOT=BASE/'data/collection/2026-12-11';HTML=ROOT/'html_collection';SUP=ROOT/'cv_supplement'
NEW_PERSONAL={
 'Sanjog Misra':'https://sanjogmisra.com/',
 'Runshan Fu':'https://runshanfu.com/',
 'Zijun Tian':'https://www.zijuntian.com/',
 'Nathan Yang':'https://sites.google.com/view/nathanyang/home',
 'Shibo Li':'https://imshibo.com/',
 'Sarang Sunder':'https://sarangsunder.com/',
 'Maximilian Matthe':'https://mpmatthe.github.io/',
 'Weiqing Zhang':'https://weiqingzhangmkt.github.io/',
 'Zekun Liu':'https://zekunliu-mkt.github.io/',
 'Ying Bao':'https://baoying-marketing.github.io/',
 'Vishal Singh':'https://www.vishalsingh.org/about'}
SEARCH_CV={
 'Sanjog Misra':'https://sanjogmisra.com/cv.pdf',
 'Runshan Fu':'https://runshanfu.com/assets/pdf/cv.pdf',
 'Xinying Hao':'https://eller.arizona.edu/sites/default/files/Xinying%20Hao%20CV_0.pdf',
 'Unnati Narang':'https://digitalmeasuresgies.s3.us-east-2.amazonaws.com/business_public/cv/unnati.pdf',
 'Nathan Yang':'https://digitalmeasuresgies.s3.us-east-2.amazonaws.com/business_public/cv/ncyang.pdf',
 'Ying Bao':'https://digitalmeasuresgies.s3.us-east-2.amazonaws.com/business_public/cv/ybao.pdf',
 'Sarang Sunder':'https://sarangsunder.com/sarang-cv.pdf',
 'Shibo Li':'https://apps.kelley.iu.edu/SystemsAPI/vitae/profilecv?username=SHILI',
 'Maximilian Matthe':'https://mpmatthe.github.io/uploads/mpmatthe.pdf',
 'Zekun Liu':'https://bpb-us-w2.wpmucdn.com/u.osu.edu/dist/9/70827/files/2023/08/CV_ZekunLiu.pdf',
 'Min Tian':'https://s3.us-east-2.amazonaws.com/files.fisher.osu.edu/public/faculty-cv/Min_CV%20%2819%29.pdf?VersionId=fmBufVBfh4yut086shClsJNv60FeZgs.',
 'Vishal Singh':'https://pages.stern.nyu.edu/~vsingh/CV.pdf',
 'Wreetabrata Kar':'https://management.buffalo.edu/content/dam/mgt/Faculty-and-Research/Marketing/Documents/wreetabrata-kar.pdf'}
BLOCKED={'doi.org','dx.doi.org','papers.ssrn.com','scholar.google.com','journals.sagepub.com','pubsonline.informs.org','link.springer.com','www.sciencedirect.com','onlinelibrary.wiley.com','www.jstor.org','www.cambridge.org','academic.oup.com','www.tandfonline.com','www.researchgate.net','orcid.org','www.linkedin.com'}
def norm(u):return urldefrag(u.strip())[0].rstrip('/').replace('http://','https://')
def main():
 report=json.loads((HTML/'roster_report.json').read_text());old=json.loads((HTML/'cv_coverage.json').read_text());cv={r['name']:r['cv_links'][0]['url'] for r in old['found']};supp={};personal={};origins={}
 for r in json.loads((SUP/'personal_results.json').read_text()):
  if not r['cv_candidates']:continue
  candidates=[c for c in r['cv_candidates'] if 'droplab.' not in c['url']]
  if not candidates:continue
  candidates.sort(key=lambda c:(not('.pdf' in c['url'].lower()),'dropbox' not in c['url']))
  supp.setdefault(r['name'],candidates[0]['url'])
 supp.update(SEARCH_CV);cv.update(supp)
 for row in report['results']:
  raw=HTML/f"raw/{row['key']}.html.gz"
  if not raw.exists():continue
  root=DOM(gzip.decompress(raw.read_bytes()).decode(errors='replace')).root;urls=[]
  for a in root.select('a'):
   href=(a.attrs.get('href') or '').strip();u=urljoin(row['url'],href);host=urlparse(u).hostname or '';label=' '.join([a.text(),a.attrs.get('aria-label') or '',a.attrs.get('title') or '']).strip();text=a.text()
   if not href or urlparse(u).scheme not in {'https','http'} or host in BLOCKED:continue
   if norm(u)==norm(row['url']):continue
   if re.search(r'\.pdf(?:\?|$)|/cv/?$|/faculty-directory/|/directory/|directory\.smeal|/faculty/people/|/faculty/Pages/profile|/programs/|/departments/|/centers/',u,re.I):continue
   strict=bool(re.search(r'personal\s*(?:web\s*(?:site|page)|site|page|homepage)|(?:^|\s)(?:visit\s+(?:my\s+)?website|homepage|personal website)(?:$|\s)',label,re.I) or re.fullmatch(r'(?:website|web site|web page)(?:\s*)',label,re.I))
   raw_url=norm(text)==norm(u) and text.startswith(('http://','https://'))
   if raw_url and not strict:
    parent=a.parent
    while parent:
     if re.search('publication|paper|citation|news|course|abstract',parent.describe(),re.I):raw_url=False;break
     parent=parent.parent
   if not(strict or raw_url):continue
   if urlparse(row['url']).hostname==host and not re.search(r'/~|/user/|/faculty/[^/]+/|/people/[^/]+/',u):continue
   if 'pikprofessors.upenn.edu' in host:continue
   if u not in urls:urls.append(u)
  if urls:personal[row['name']]=urls;origins[row['name']]='saved_official_profile'
 for name,url in NEW_PERSONAL.items():
  if url not in personal.setdefault(name,[]):personal[name].append(url)
  origins[name]='saved_search_or_personal_page_evidence'
 summaries=[]
 for s in sorted({r['school'] for r in report['results']}):
  rows=[r for r in report['results'] if r['school']==s]
  summaries.append({'school':s,'total':len(rows),'cv':sum(r['name'] in cv for r in rows),'personal':sum(r['name'] in personal for r in rows),'photo':sum(r.get('fields',{}).get('photo_urls',False) for r in rows)})
 data={'scope':'27 HTML universities; 251 faculty; no new requests in this report','total':len(report['results']),'cv_found':sum(s['cv'] for s in summaries),'cv_additional':len(supp),'cv_percent':round(100*sum(s['cv'] for s in summaries)/len(report['results']),1),'personal_found':sum(s['personal'] for s in summaries),'personal_percent':round(100*sum(s['personal'] for s in summaries)/len(report['results']),1),'photos_found':sum(s['photo'] for s in summaries),'schools':summaries,'personal_records':[{'name':name,'urls':u,'provenance':origins[name]} for name,u in personal.items()],'cv_supplements':[{'name':name,'cv_url':url,'status':'link_identified_download_not_checked'} for name,url in supp.items()],'missing_personal':[{'school':r['school'],'name':r['name'],'profile_url':r['url']} for r in report['results'] if r['name'] not in personal]}
 (SUP/'asset_coverage.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:v for k,v in data.items() if k not in ['schools','personal_records','cv_supplements','missing_personal']},ensure_ascii=False));print('Schools',summaries)
 # Flag links to other institutions' faculty directories for reviewer inspection.
 print('Review institutional links:',[(n,u) for n,us in personal.items() for u in us if any(x in u for x in ['rhsmith.umd.edu','kelley.iu.edu','www.stern.nyu.edu','www.marshall.usc.edu','marketing.wharton.upenn.edu'])])
if __name__=='__main__':main()

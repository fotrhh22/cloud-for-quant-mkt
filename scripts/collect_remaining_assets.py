"""Assemble remaining eight schools' public asset links from saved, attributed evidence."""
import concurrent.futures,json,re,sys
from pathlib import Path
from urllib.parse import urljoin,urlparse,parse_qs,quote
from urllib.request import Request,urlopen
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1];ROOT=BASE/'data/collection/2026-12-11/remaining_assets';TARGETS=json.loads((ROOT/'targets.json').read_text())
CV=re.compile(r'\bc\.?\s*v\.?\b|curriculum\s+vitae|\bvitae?\b|\bresume\b',re.I)
PERS=re.compile(r'personal\s*(?:web\s*(?:site|page)|site|homepage)|^website$|^homepage$|^web\s*page$',re.I)
def main():
 rows={}
 for line in (ROOT/'browser_assets.tsv').read_text().splitlines():
  s,n,c,p,i=line.split('|');target=next(r for r in TARGETS if r['school']==int(s) and r['name']==n)
  rows[(int(s),n)]={'school':int(s),'name':n,'profile_url':target['url'],'cv_urls':[c] if c else [],'personal_urls':[p] if p else [],'photo_urls':[i] if i else [],'evidence':'browser_dom:2026-12-11'}
 rows[(11,'Tomomichi Amano')]['profile_url']='https://www.hbs.edu/faculty/Pages/profile.aspx?facId=938509'
 rows[(13,'Jessica Fong')]['profile_url']='https://michiganross.umich.edu/faculty-research/faculty/jessica-fong'
 for r in TARGETS:
  if r['school'] not in [14,17]:continue
  f=BASE/r['source_file'];d=json.loads(f.read_text()) if f.suffix=='.json' and f.exists() else {}
  links=d.get('links',[]);imgs=d.get('images',[])
  cv=[a['url'] for a in links if CV.search(a.get('text',''))]
  personal=[a['url'] for a in links if PERS.search(a.get('text','')) and not re.search('book website|cmu homepage',a.get('text',''),re.I)]
  images=[i['src'] for i in imgs if i.get('src','').startswith('http') and not re.search(r'logo|youtube|data:',i['src'],re.I)]
  rows[(r['school'],r['name'])]={'school':r['school'],'name':r['name'],'profile_url':r['url'],'cv_urls':cv,'personal_urls':personal,'photo_urls':images[:1],'evidence':r['source_file']}
 root=DOM((ROOT/'utd_directory_api.json').read_text()).root
 for r in [t for t in TARGETS if t['school']==23]:
  words=r['name'].lower().split();pics=[n for n in root.select('img') if words[-1] in (n.attrs.get('alt') or '').lower() and (words[0] in (n.attrs.get('alt') or '').lower() or len(words[0])==1)]
  if not pics:
   candidates=[n for n in root.select('img') if words[-1] in (n.attrs.get('alt') or '').lower()]
   if len(candidates)==1:pics=candidates
  rows[(23,r['name'])]={'school':23,'name':r['name'],'profile_url':r['url'],'cv_urls':[],'personal_urls':[],'photo_urls':[pics[0].attrs['src']] if pics else [],'evidence':'https://jsom.utdallas.edu/faculty/api.php?area=marketing'}
 for r in TARGETS:
  rows.setdefault((r['school'],r['name']),{'school':r['school'],'name':r['name'],'profile_url':r['url'],'cv_urls':[],'personal_urls':[],'photo_urls':[],'evidence':'pending'})
 # Keep manually reviewed additional sources separate and reproducible.
 if (ROOT/'supplements.json').exists():
  for x in json.loads((ROOT/'supplements.json').read_text()):
   r=rows[(x['school'],x['name'])]
   for field in ['cv_urls','personal_urls','photo_urls']:
    r[field]=list(dict.fromkeys(r[field]+x.get(field,[])))
   r.setdefault('supplement_evidence',[]).append(x.get('source_url') or x.get('evidence'))
 out=list(rows.values());(ROOT/'assets.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'rows':len(out),'cv':sum(bool(r['cv_urls']) for r in out),'personal':sum(bool(r['personal_urls']) for r in out),'photo':sum(bool(r['photo_urls']) for r in out)},ensure_ascii=False))
 # Public personal pages used to fill missing CVs without downloading PDF files.
 tasks=[{'school':r['school'],'name':r['name'],'url':u} for r in out if not r['cv_urls'] for u in r['personal_urls']]
 (ROOT/'personal_tasks.json').write_text(json.dumps(tasks,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()

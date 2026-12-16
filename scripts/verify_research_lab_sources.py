"""Collect public landing/team/research pages for review, without treating mentions as membership."""
import concurrent.futures,json,re,sys
from pathlib import Path
from urllib.parse import urlparse
from discover_research_labs import ROOT,OUT,fetch,canonical,IGNORE
STRONG=re.compile(r'market|customer|consumer|digital|analytics|intelligen|experiment|pricing|retail|data science|social analytics|decision|human.ai|causal|platform|business research',re.I)
ENTITY=re.compile(r'\blabs?\b|\bcent(?:er|re)\b|\binstitute\b|\binitiative\b',re.I)
DIRECTORY=re.compile(r'^(?:research )?(?:centers?|institutes?|labs?)(?:,| and| &| /| of|$)',re.I)
DENY=re.compile(r'career|international|global business|finance|financial|real estate|energy|climate|alumni|communication|leadership coaching|supply.chain|student|leadership and ethics',re.I)
def identity(url):
 p=urlparse(url);return p.netloc.lower().removeprefix('www.')+p.path.rstrip('/').removesuffix('/index.html').removesuffix('/index.php')
def main():
 reviewed=json.loads((ROOT/'data/research_labs.json').read_text())['organizations']
 seeds=[dict(s,url=s['official_site_url'] or s['candidate_url'] or s['evidence_url']) for s in reviewed]
 candidates=json.loads((OUT/'candidate_links.json').read_text());tasks={identity(s['url']):{'url':s['url'],'kind':'seed','seed':s} for s in seeds};decisions=[]
 for c in candidates:
  text=' / '.join(c['labels']);kind='out_of_scope_or_non_entity'
  if len(text)<180 and ENTITY.search(text) and STRONG.search(text) and not DENY.search(text):kind='organization_candidate'
  elif re.search(r'research.centers|centers.institutes|centers.and.initiatives|research.labs|institutes.centers|centers-labs|institutes-and-centers',c['url'],re.I) and (DIRECTORY.search(text) or re.search('centers|institutes|labs',text,re.I)) and len(text)<100:kind='university_directory'
  if kind!='out_of_scope_or_non_entity':tasks.setdefault(identity(c['url']),{'url':c['url'],'kind':kind})
  decisions.append({'url':c['url'],'labels':c['labels'],'disposition':kind,'review_status':'automatic_triage_not_final'})
 records=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
  futures={pool.submit(fetch,t['url']):t for t in tasks.values()}
  for n,f in enumerate(concurrent.futures.as_completed(futures),1):
   task=futures[f];r=f.result();records.append({**task,**{k:r.get(k) for k in ['url','requested_url','title','success','status','error','checked_at']}})
   if n%40==0:print(json.dumps({'landing_pages':n,'total':len(tasks)}),flush=True)
 (OUT/'organization_page_checks.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));(OUT/'candidate_dispositions.json').write_text(json.dumps(decisions,ensure_ascii=False,indent=2))
 follow={}
 for row in records:
  if row['kind']=='university_directory' or not row.get('success'):continue
  page=fetch(row['requested_url']);base=urlparse(page['url']);links=[]
  for a in page.get('links',[]):
   p=urlparse(a['url'])
   if p.netloc!=base.netloc or p.path==base.path:continue
   if re.search('people|team|leadership|affiliates|fellows|faculty|publications|datasets|resources|research|projects|labs',a['text'],re.I) and not re.search('directory|admission|programs|degree|staff|alumni|undergrad|executive|syllab|course|faculty.research$',a['text'],re.I):
    if base.path not in ('','/') and not p.path.startswith(base.path.rstrip('/')):continue
    links.append(a)
  # Prefer membership sources; retain first research/resource links too.
  links.sort(key=lambda a:0 if re.search('team|leadership|affiliat|fellow|people',a['text'],re.I) else 1)
  for a in links[:6]:follow.setdefault(a['url'],{'url':a['url'],'parent_urls':[],'label':a['text']})['parent_urls'].append(row['requested_url'])
 checks=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
  futures={pool.submit(fetch,u):v for u,v in follow.items()}
  for f in concurrent.futures.as_completed(futures):
   r=f.result();checks.append({**futures[f],**{k:r.get(k) for k in ['success','status','title','error']}})
 (OUT/'organization_followups.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
 print(json.dumps({'landing_pages':len(records),'successful':sum(bool(r['success']) for r in records),'followups':len(checks),'followups_successful':sum(bool(r['success']) for r in checks)}),flush=True)
if __name__=='__main__':main()

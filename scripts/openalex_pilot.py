"""Bounded 5-person OpenAlex pilot. Cached responses; key is sent only in a header."""
import json,re,time,unicodedata,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/openalex_pilot';OUT.mkdir(exist_ok=True)
NAMES=['Giovanni Compiani','Bradley Shapiro','Eric Bradlow','Eva Ascarza','Hema Yoganarasimhan']
def normalize(s):return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip()
def api(endpoint,params,cache):
 p=OUT/cache
 if p.exists():return json.loads(p.read_text())
 env={k:v.strip().strip('\"\x27') for l in (ROOT/'.env').read_text().splitlines() if '=' in l for k,v in [l.split('=',1)]}
 url='https://api.openalex.org/'+endpoint+'?'+urllib.parse.urlencode(params)
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'Authorization':'Bearer '+env['OPENALEX_API_KEY'],'User-Agent':'QuantMarketingPilot/1.0'})
   with urllib.request.urlopen(req,timeout=35) as response:d=json.load(response)
   p.write_text(json.dumps(d,ensure_ascii=False)+'\n');return d
  except urllib.error.HTTPError as e:
   if e.code not in [429,500,502,503] or attempt==2:raise RuntimeError(f'OpenAlex HTTP {e.code} on {endpoint}') from None
   time.sleep(2*(attempt+1))
 raise RuntimeError('OpenAlex request failed')
def abstract(index):
 if not index:return None
 words={p:w for w,positions in index.items() for p in positions}
 return ' '.join(words.get(i,'') for i in range(max(words)+1)) if words else None
def cv_matches(title,text):
 t=normalize(title);words=t.split()
 if len(words)<5:return False
 if t in text:return True
 shingles=[' '.join(words[i:i+6]) for i in range(len(words)-5)]
 return sum(s in text for s in shingles)>=max(2,len(shingles)*.65)
def main():
 cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());results=[]
 saved=json.loads((ROOT/'data/collection/2026-12-11/html_collection/roster_report.json').read_text())['results'];lookup={(r['school'],r['name']):r for r in saved}
 for name in NAMES:
  person=next(r for r in cat['faculty'] if r['name']==name);fid=person['id'];cvpath=ROOT/'data/education_collection/attempts'/f'{fid}.json';cv=json.loads(cvpath.read_text()) if cvpath.exists() else {};cvtext=normalize(' '.join(p['text'] for p in cv.get('pages',[])))
  profile=lookup.get((person['university_order'],name));official_path=ROOT/profile['record_file'] if profile else None
  official=json.loads(official_path.read_text()) if official_path and official_path.is_file() else {}
  official_text=normalize(' '.join(w.get('citation_raw') or w.get('title') or '' for w in official.get('works',[])))
  official_dois={str(doi).lower().split('?')[0].removeprefix('https://doi.org/') for w in official.get('works',[]) for doi in w.get('doi_candidates',[])}
  found=api('authors',{'search':name,'per-page':5},fid+'-authors.json')['results'];candidates=[]
  for author in found:
   # Avoid spending work calls on unrelated search suggestions.
   parts=normalize(name).split();an=normalize(author['display_name'])
   if parts[-1] not in an or parts[0] not in an:continue
   aid=author['id'].split('/')[-1]
   works=api('works',{'filter':'authorships.author.id:'+aid,'sort':'publication_date:desc','per-page':100},aid+'-works.json')
   matched=[{'id':w['id'],'title':w['title'],'year':w['publication_year']} for w in works['results'] if cv_matches(w.get('title') or '',cvtext)]
   official_matched=[{'id':w['id'],'title':w['title'],'year':w['publication_year'],'doi_match':bool(w.get('doi') and w['doi'].lower().removeprefix('https://doi.org/') in official_dois)} for w in works['results'] if cv_matches(w.get('title') or '',official_text) or (w.get('doi') and w['doi'].lower().removeprefix('https://doi.org/') in official_dois)]
   inst=author.get('last_known_institutions') or [];history=author.get('affiliations') or []
   candidates.append({'author_id':author['id'],'name':author['display_name'],'orcid':author.get('orcid'),'works_count':works['meta']['count'],'institutions':[i['display_name'] for i in inst],'affiliation_history':[{'institution':a['institution']['display_name'],'years':a.get('years',[])} for a in history],'cv_title_matches':matched,'official_work_matches':official_matched,'official_evidence_file':str(official_path.relative_to(ROOT)) if official_path else None,'works_response_file':str((OUT/(aid+'-works.json')).relative_to(ROOT))})
  def evidence_count(c):return len({m['id'] for m in c['cv_title_matches']+c['official_work_matches']})
  candidates.sort(key=evidence_count,reverse=True)
  top=candidates[0] if candidates else None
  # Evidence gate; no identity claims based on name alone.
  confirmed=bool(top and evidence_count(top)>=2 and (len(candidates)==1 or evidence_count(top)>evidence_count(candidates[1])))
  records=[]
  if top:
   raw=json.loads((ROOT/top['works_response_file']).read_text())['results']
   for w in raw:
    if not ('2022-01-01' <= w.get('publication_date','') <= '2026-12-11'):continue
    if w.get('is_retracted') or w.get('type') not in ['article','preprint','review','book-chapter']:continue
    source=(w.get('primary_location') or {}).get('source') or {}
    own=[a for a in w.get('authorships',[]) if (a.get('author') or {}).get('id')==top['author_id']]
    records.append({'id':w['id'],'doi':w.get('doi'),'title':w['title'],'publication_date':w['publication_date'],'year':w['publication_year'],'type':w['type'],'source':source.get('display_name'),'abstract':abstract(w.get('abstract_inverted_index')),'openalex_keywords':w.get('keywords') or [],'topics':w.get('topics') or [],'author_affiliations':[i['display_name'] for a in own for i in a.get('institutions',[])],'landing_page_url':(w.get('primary_location') or {}).get('landing_page_url')})
  groups={}
  for w in records:
   key=normalize(re.sub(r'^EXPRESS:\s*','',w['title'],flags=re.I))
   groups.setdefault(key,[]).append(w)
  deduplicated=[]
  for versions in groups.values():
   preferred=sorted(versions,key=lambda w:(w['type']=='article',bool(w['abstract']),w['publication_date']),reverse=True)[0]
   deduplicated.append({**preferred,'version_ids':[w['id'] for w in versions],'versions':[{'id':w['id'],'doi':w['doi'],'type':w['type'],'date':w['publication_date']} for w in versions]})
  deduplicated.sort(key=lambda w:w['publication_date'],reverse=True)
  result={'faculty_id':fid,'name':name,'university_id':person['university_id'],'official_profile_url':person['official_profile_url'],'cv_evidence_file':str(cvpath.relative_to(ROOT)),'identity_status':'source_works_matched' if confirmed else 'needs_review','selected_author_id':top['author_id'] if confirmed else None,'candidate_author_id':top['author_id'] if top else None,'candidates':candidates,'recent_works':records,'recent_works_status':'identity_checked' if confirmed else 'candidate_only_not_publishable','deduplicated_recent_works':deduplicated,'deduplicated_count':len(deduplicated),'deduplicated_with_abstract':sum(bool(w['abstract']) for w in deduplicated),'deduplication_note':'Exact normalized title; strips EXPRESS prefix. Different-title versions still require review.','recent_works_count':len(records),'with_abstract':sum(bool(w['abstract']) for w in records),'scope_note':'2022-01-01 to 2026-12-11; latest 100 works per author; not a complete publication bibliography'}
  results.append(result);print(json.dumps({'name':name,'status':result['identity_status'],'candidates':len(candidates),'cv_matches':len(top['cv_title_matches']) if top else 0,'official_matches':len(top['official_work_matches']) if top else 0,'works':len(records),'abstracts':result['with_abstract'],'author':result['selected_author_id']},ensure_ascii=False),flush=True)
 (OUT/'results.json').write_text(json.dumps({'checked_on':'2026-12-11','results':results},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()

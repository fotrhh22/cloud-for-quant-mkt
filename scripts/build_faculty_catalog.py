"""Offline, deterministic catalog merge. No faculty network requests or inferred fields."""
import collections,gzip,hashlib,json,re,uuid
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from faculty_html.dom import DOM
BASE=Path(__file__).resolve().parents[1];DATA=BASE/'data';COL=DATA/'collection/2026-12-11';HTML=COL/'html_collection';REM=COL/'remaining_assets';SUP=COL/'cv_supplement'
def read(path,default=None):return json.loads(path.read_text()) if path.exists() else default
NS=uuid.UUID('1e4231c9-fcd7-5a50-9aa5-0c0d547064b5')
def clean_url(value):
 if not value:return None
 # Some reviewed source URL fields also contain an annotation after a semicolon.
 value=value.strip().split(' ; ')[0].replace(' ','%20')
 if urlparse(value).scheme not in ['https','http'] or any(c.isspace() for c in value):return None
 return value

def asset(url,source_url,evidence_file,method='saved_source',note=None):
 url=clean_url(url);source_url=clean_url(source_url)
 if not url:return None
 expiry=parse_qs(urlparse(url).query).get('expire',[None])[0]
 return {'url':url,'status':'link_found','download_verified':False,'sources':[{'url':source_url or url,'evidence_file':evidence_file,'method':method,'checked_on':'2026-12-11'}],
  'expires_at':datetime.fromtimestamp(int(expiry),timezone.utc).isoformat() if expiry and expiry.isdigit() else None, 'note':note}

def main():
 roster=read(DATA/'collection/2026-12-10/verification/verified_roster.json');registry=read(DATA/'faculty_directory_sources.json')['records'];counts=collections.Counter(r['name'] for r in roster)
 base_report=read(HTML/'roster_report.json')['results'];html_lookup={(r['school'],r['name']):r for r in base_report}
 cv_lookup={(r['school'],r['name']):r for r in read(HTML/'cv_coverage.json')['found']}
 reviewed=read(SUP/'asset_coverage.json');supp_cv={r['name']:r for r in reviewed['cv_supplements']};personal={r['name']:r for r in reviewed['personal_records']}
 remaining={(r['school'],r['name']):r for r in read(REM/'assets.json',[])}
 # Additional CV links already saved before collection was stopped.
 for r in read(REM/'personal_results.json',[]):
  if not r.get('cv_candidates'):continue
  target=remaining.get((r['school'],r['name']))
  if target and not target['cv_urls']:target['cv_urls']=[r['cv_candidates'][0]['url']];target['cv_extra_source']=r['url']
 # This API response and browser observation were already collected; no request here.
 cunningham=read(REM/'cunningham_api.json')
 if cunningham:
  def leaves(x):
   if isinstance(x,dict):
    for v in x.values():yield from leaves(v)
   elif isinstance(x,list):
    for v in x:yield from leaves(v)
   elif isinstance(x,str):yield x
  dom=DOM(' '.join(v for v in leaves(cunningham) if '<' in v)).root
  r=remaining[(17,'William Cunningham')];r['cv_urls']=[a.attrs['href'] for a in dom.select('a') if a.attrs.get('href') and re.search('vita|cv',a.text(),re.I)];r['photo_urls']=[n.attrs['src'] for n in dom.select('img') if n.attrs.get('src','').startswith('https://profiles.digitalmeasures.com/')][:1];r['evidence']='data/collection/2026-12-11/remaining_assets/cunningham_api.json'
 remaining[(28,'Neil A Morgan')]['evidence']='data/collection/2026-12-11/remaining_assets/neil_morgan_saved_observation.json';remaining[(28,'Neil A Morgan')]['cv_urls']=['https://d2w1q8smhohfza.cloudfront.net/namorgan/pci/NAM%20-%20Vita%20(Wisc)-1.docx'];remaining[(28,'Neil A Morgan')]['profile_url']='https://business.wisc.edu/directory/profile/neil-a-morgan/'
 overrides={(r['school'],r['name']):r for r in read(HTML/'profile_url_overrides.json',[])}
 asset_overrides={(r['school'],r['name']):r for r in read(DATA/'faculty_asset_overrides.json',[])}
 education={r['faculty_id']:r for r in read(DATA/'education_collection/education.json',{}).get('records',[])}
 research={r['faculty_id']:r for r in read(DATA/'openalex_collection/results.json',{}).get('records',[])}
 faculty=[]
 for row in roster:
  school=row['school'];name=row['name'];proof=row['current_appointment'] if 'quote' in row['current_appointment'] else row['current_appointment'].get('supporting_evidence',{});key=(school,name);stable='u'+str(school)+'-'+re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-');issues=[]
  profile=clean_url(row.get('profile_url')) or clean_url(row['current_appointment']['url']);profile_source=row['current_appointment']['source_file']
  if key in overrides:profile=overrides[key]['url']
  p=HTML/f"profiles/{html_lookup[key]['key']}.json" if key in html_lookup else None;record=read(p,{}) if p else {};cv=None;website=None;photo=None
  if key in cv_lookup:
   a=cv_lookup[key]['cv_links'][0];cv=asset(a['url'],profile,'data/collection/2026-12-11/html_collection/cv_coverage.json')
  if name in supp_cv and counts[name]==1:
   a=supp_cv[name];url=a['cv_url'];origin=next((r['url'] for r in read(SUP/'personal_results.json',[]) if r['name']==name and any(c['url']==url for c in r['cv_candidates'])),url)
   cv=asset(url,origin,'data/collection/2026-12-11/cv_supplement/asset_coverage.json','saved_personal_page_or_search')
  if name in personal and counts[name]==1:
   a=personal[name];url=a['urls'][0];website=asset(url,profile if a['provenance']=='saved_official_profile' else url,'data/collection/2026-12-11/cv_supplement/asset_coverage.json',a['provenance'])
  elif counts[name]>1:
   issues.append('same_name_in_multiple_universities_not_merged')
   # A name-only merge may mix the two records. Use their own profile's links instead.
   for url in record.get('links',{}).get('personal',[]):
    if 'doi.org' not in url and url!=profile and not re.search('ssrn|scholar.google|sagepub|informs|springer',url):website=asset(url,profile,str(p.relative_to(BASE)));break
  if record.get('photo_urls'):photo=asset(record['photo_urls'][0]['url'],profile,record.get('evidence_file') or str(p.relative_to(BASE)))
  if key in remaining:
   a=remaining[key];profile=a['profile_url'];profile_source=a['evidence']
   source_url=a['evidence'] if a['evidence'].startswith('https://') else profile
   evidence_file='data/collection/2026-12-11/remaining_assets/browser_assets.tsv' if a['evidence'].startswith('browser_dom:') else 'data/collection/2026-12-11/remaining_assets/utd_directory_api.json' if a['evidence'].startswith('https://jsom.') else a['evidence']
   if key==(17,'William Cunningham'):source_url='https://profiles.digitalmeasures.com/clients/33273f60-e36d-5e3d-aef8-1d2311a16a9c?reportId=f1ba5042-450f-11ef-9a63-33d5f7cc5693&identifierKey=username&identifierValue=whc1'
   if a.get('cv_extra_source'):evidence_file='data/collection/2026-12-11/remaining_assets/personal_results.json'
   cv=asset(a['cv_urls'][0],a.get('cv_extra_source') or source_url,evidence_file) if a['cv_urls'] else None
   website=asset(a['personal_urls'][0],source_url,evidence_file) if a['personal_urls'] else None
   photo=asset(a['photo_urls'][0],source_url,evidence_file) if a['photo_urls'] else None
  if key in asset_overrides:
   photo=asset_overrides[key].get('photo',photo)
  if not profile:issues.append('official_profile_url_unresolved')
  if profile and not re.search(r'/profile|/people/|/personnel/|/faculty/[^/]+|/directory/(?:person|bio)|/\d+-',profile,re.I):issues.append('profile_link_may_be_directory_or_other_source')
  assets={'photo':photo,'cv':cv,'personal_website':website}
  statuses={field:(a['status'] if a else 'not_found_in_collected_sources') for field,a in assets.items()}
  missing=[field for field,a in assets.items() if not a]
  faculty.append({'id':str(uuid.uuid5(NS,stable)),'slug':stable,'name':name,'university_id':'u'+str(school),'university_order':school,
   'rank':row['rank'],'appointment_type':'joint' if row.get('joint_appointment') else 'regular','title_raw':proof['quote'],'research_class':row['research_class'],'official_profile_url':profile,
   'affiliation_source':{'url':clean_url(proof.get('url')),'evidence_file':proof.get('source_file'),'quote':proof['quote'],'checked_on':row['checked_on']},
   'assets':assets,'field_status':statuses,'missing_fields':missing,'issues':issues,'checked_on':row['checked_on'],
   'research_summary':None,'education':[e for e in education.get(str(uuid.uuid5(NS,stable)),{}).get('entries',[]) if not e['needs_review']],'education_status':education.get(str(uuid.uuid5(NS,stable)),{}).get('status','not_processed'),'research_works':research.get(str(uuid.uuid5(NS,stable)),{}).get('research_works',[]),'research_status':research.get(str(uuid.uuid5(NS,stable)),{}).get('status','not_collected'),'openalex_author_ids':research.get(str(uuid.uuid5(NS,stable)),{}).get('author_ids',[]),'keywords':[]})
 from openalex_keyword_counts import enrich_faculty
 for person in faculty:enrich_faculty(person)
 logos={r['school']:r for r in read(DATA/'university_logos.json',[])}
 universities=[]
 for r in registry:
  school=r['scope_order'];logo=logos.get(school,{});universities.append({'id':'u'+str(school),'scope_order':school,'name':r['university'],'business_school':r['business_school'],'faculty_directory_url':r['url'],'logo':logo or None})
 summary={'university_count':len(universities),'faculty_count':len(faculty),'asset_counts':{field:sum(bool(r['assets'][field]) for r in faculty) for field in ['photo','cv','personal_website']},'name_collisions':[n for n,c in counts.items() if c>1],'logo_count':sum(bool(u['logo'] and u['logo'].get('local_url')) for u in universities),'research_content_status':'openalex_allowlist_published' if research else 'not_collected','faculty_with_research':sum(bool(r['research_works']) for r in faculty),'research_work_links':sum(len(r['research_works']) for r in faculty)}
 result={'schema_version':1,'built_from':'saved_sources_only; logos separately requested','checked_on':'2026-12-11','summary':summary,'universities':universities,'faculty':faculty}
 (DATA/'faculty_catalog.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 (DATA/'faculty_catalog_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 assert len(faculty)==331 and len(universities)==35 and len({r['id'] for r in faculty})==331
 for r in faculty:
  for key,a in r['assets'].items():
   assert (a is None)==(key in r['missing_fields'])
   if a:assert (clean_url(a['url']) or a['url'].startswith('/faculty-photos/')) and a['sources'] and a['sources'][0]['evidence_file']
 print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()

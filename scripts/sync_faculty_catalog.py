"""Idempotent, atomic catalog import. No crawling; credentials stay in environment."""
import hashlib,json,re,uuid
from pathlib import Path
from neon_db import query
from directory_projection import directory_payload
BASE=Path(__file__).resolve().parents[1]
NS=uuid.UUID('1e4231c9-fcd7-5a50-9aa5-0c0d547064b5')
def ident(value):return str(uuid.uuid5(NS,value))
def q(v):return 'NULL' if v is None else "'"+str(v).replace("'","''")+"'"
def payload(v):return q(json.dumps(v,ensure_ascii=False))+'::jsonb'
def main():
 path=BASE/'data/faculty_catalog.json';cat=json.loads(path.read_text());assert len(cat['faculty'])==331 and len(cat['universities'])==35
 seed=(BASE/'db/seeds/001_universities.sql').read_text();seed=re.sub(r'^\s*(?:BEGIN|COMMIT);\s*$', '',seed,flags=re.M)
 statements=['BEGIN;','SET LOCAL search_path TO quant_mkt,public;',seed,(BASE/'db/migrations/002_directory_catalog.sql').read_text()]
 for u in cat['universities']:
  ref=f"(SELECT id FROM universities WHERE scope_order={u['scope_order']})"
  statements.append(f"INSERT INTO directory_universities(university_id,scope_order,payload) VALUES({ref},{u['scope_order']},{payload(u)}) ON CONFLICT(university_id) DO UPDATE SET payload=excluded.payload,updated_at=now();")
 for r in cat['faculty']:
  fid=q(r['id']);uid=f"(SELECT id FROM universities WHERE scope_order={r['university_order']})";checked=q(r['checked_on'])+'::timestamptz';source=r['affiliation_source'];assets=r['assets']
  statements.append(f"INSERT INTO faculty(id,slug,display_name,official_profile_url,personal_website_url,cv_url,research_class,inclusion_status,inclusion_reason,verified_at) VALUES({fid},{q(r['slug'])},{q(r['name'])},{q(r['official_profile_url'])},{q(assets['personal_website']['url'] if assets['personal_website'] else None)},{q(assets['cv']['url'] if assets['cv'] else None)},'quant','included','Imported from existing reviewed roster; CB excluded, Strategy included',{checked}) ON CONFLICT(id) DO UPDATE SET display_name=excluded.display_name,official_profile_url=excluded.official_profile_url,personal_website_url=excluded.personal_website_url,cv_url=excluded.cv_url,updated_at=now();")
  aid=q(ident(r['slug']+':affiliation'))
  statements.append(f"INSERT INTO affiliations(id,faculty_id,university_id,title_raw,academic_rank,appointment_type,is_current,is_primary,verified_at) VALUES({aid},{fid},{uid},{q(r['title_raw'])},{q(r['rank'])},{q(r['appointment_type'])},true,true,{checked}) ON CONFLICT(id) DO UPDATE SET title_raw=excluded.title_raw,academic_rank=excluded.academic_rank,appointment_type=excluded.appointment_type,updated_at=now();")
  statements.append(f"INSERT INTO directory_faculty_records(faculty_id,university_id,record_key,payload) VALUES({fid},{uid},{q(r['slug'])},{payload(directory_payload(r))}) ON CONFLICT(faculty_id) DO UPDATE SET payload=excluded.payload,university_id=excluded.university_id,updated_at=now();")
  for key,kind in [('photo','faculty_photo'),('cv','cv')]:
   a=assets[key]
   if not a:continue
   url=a['sources'][0]['url'] or r['official_profile_url'];source_type='official_profile' if url==r['official_profile_url'] else 'cv' if url==a['url'] and key=='cv' else 'personal_site';sid=q(ident('source:'+url))
   statements.append(f"INSERT INTO sources(id,url,source_type) VALUES({sid},{q(url)},{q(source_type)}) ON CONFLICT(url) DO NOTHING;")
   sid=f"(SELECT id FROM sources WHERE url={q(url)})";asset_id=q(ident(r['slug']+':'+key+':'+a['url']))
   statements.append(f"INSERT INTO assets(id,kind,faculty_id,source_id,original_url,rights_status,verification_status,is_primary) VALUES({asset_id},{q(kind)},{fid},{sid},{q(a['url'])},'unknown','pending',false) ON CONFLICT(id) DO UPDATE SET original_url=excluded.original_url,source_id=excluded.source_id;")
 statements.append((BASE/'db/migrations/003_education_extraction.sql').read_text())
 audit={r['faculty_id']:r for r in json.loads((BASE/'data/education_collection/education.json').read_text())['records']} if (BASE/'data/education_collection/education.json').exists() else {}
 for r in cat['faculty']:
  fid=q(r['id'])
  if r['id'] not in audit:continue
  extraction=audit[r['id']]
  statements.append(f"INSERT INTO faculty_education_extractions(faculty_id,status,payload) VALUES({fid},{q(extraction['status'])},{payload(extraction)}) ON CONFLICT(faculty_id) DO UPDATE SET status=excluded.status,payload=excluded.payload,updated_at=now();")
  statements.append(f"DELETE FROM education WHERE faculty_id={fid} AND id IN (SELECT education_id FROM education_source_evidence WHERE extraction_method='cv_then_official_profile');")
  for e in r.get('education',[]):
   eid=q(e['id'])
   statements.append(f"INSERT INTO education(id,faculty_id,institution_name_raw,degree_level,degree_name_raw,field_of_study,graduation_year,completion_status) VALUES({eid},{fid},{q(e['school'])},{q(e['degree_level'])},{q(e['degree_name_raw'])},{q(e['field'])},{q(e['year'])},{q(e['completion_status'])}) ON CONFLICT(id) DO NOTHING;")
   statements.append(f"INSERT INTO education_source_evidence(education_id,payload) VALUES({eid},{payload(e['sources'])}) ON CONFLICT(education_id) DO UPDATE SET payload=excluded.payload,updated_at=now();")
 if (BASE/'data/openalex_collection/results.json').exists():
  from sync_openalex_research import statements as research_statements
  statements+=research_statements(cat)
 for u in cat['universities']:
  logo=u.get('logo')
  if not logo or not logo.get('local_url'):continue
  url=logo.get('source_page') or u['faculty_directory_url'];uid=f"(SELECT id FROM universities WHERE scope_order={u['scope_order']})";sid=q(ident('source:'+url));aid=q(ident('logo:'+u['id']+':'+logo['sha256']))
  statements.append(f"INSERT INTO sources(id,url,source_type) VALUES({sid},{q(url)},'brand') ON CONFLICT(url) DO NOTHING;")
  statements.append(f"INSERT INTO assets(id,kind,university_id,source_id,original_url,content_sha256,rights_status,verification_status,is_primary) VALUES({aid},'school_logo',{uid},(SELECT id FROM sources WHERE url={q(url)}),{q(logo.get('source_url') or logo['local_url'])},{q(logo['sha256'])},'unknown','pending',false) ON CONFLICT(id) DO NOTHING;")
 digest=hashlib.sha256(path.read_bytes()).hexdigest();statements.append(f"INSERT INTO directory_import_runs(content_sha256,faculty_count,university_count) VALUES({q(digest)},331,35) ON CONFLICT DO NOTHING;")
 statements+=['COMMIT;',"SELECT json_build_object('faculty',(SELECT count(*) FROM quant_mkt.directory_faculty_records),'universities',(SELECT count(*) FROM quant_mkt.directory_universities),'assets',(SELECT count(*) FROM quant_mkt.assets))::text;"]
 # A server-side block avoids one remote round trip per row/statement.
 body='\n'.join(statements[1:-3])
 sql='BEGIN; DO $catalog_import$ BEGIN\n'+body+'\nEND $catalog_import$;\n'+'\n'.join(statements[-3:])
 result=query(sql);print(result.splitlines()[-1])
if __name__=='__main__':main()

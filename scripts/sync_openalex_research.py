"""Atomic import of published, allowlisted OpenAlex works and audit records."""
import argparse,json
from pathlib import Path
from neon_db import query
from directory_projection import directory_payload
from sync_faculty_catalog import ident,q,payload,BASE

def statements(cat):
 data=json.loads((BASE/'data/openalex_collection/results.json').read_text());policy=json.loads((BASE/'data/openalex_venue_policy.json').read_text());out=[(BASE/'db/migrations/004_openalex_research.sql').read_text(),f"INSERT INTO openalex_venue_policies(version,payload) VALUES({policy['version']},{payload(policy)}) ON CONFLICT(version) DO UPDATE SET payload=excluded.payload,updated_at=now();"]
 out.append((BASE/'db/migrations/005_openalex_venue_scope.sql').read_text())
 raw={r['faculty_id']:r for r in data['records']};seen=set()
 for r in cat['faculty']:
  fid=q(r['id']);audit=raw[r['id']]
  out.append(f"DELETE FROM faculty_identifiers WHERE faculty_id={fid} AND provider='openalex' AND verified_at IS NULL;")
  # Large per-candidate source metadata is kept locally; matching evidence remains in Neon.
  audit={k:v for k,v in audit.items() if k!='research_works'}
  out.append(f"INSERT INTO faculty_openalex_sync(faculty_id,status,payload) VALUES({fid},{q(audit['status'])},{payload(audit)}) ON CONFLICT(faculty_id) DO UPDATE SET status=excluded.status,payload=excluded.payload,updated_at=now();")
  out.append(f"DELETE FROM work_authors WHERE faculty_id={fid} AND version_id IN (SELECT version_id FROM openalex_work_records);")
  for aid in r.get('openalex_author_ids',[]):
   out.append(f"INSERT INTO faculty_identifiers(faculty_id,provider,external_id) VALUES({fid},'openalex',{q(aid)}) ON CONFLICT(provider,external_id) DO NOTHING;")
  for w in r.get('research_works',[]):
   key='doi:'+w['doi'] if w.get('doi') else w['id'];wid=q(ident('openalex-work:'+key));vid=q(ident('openalex-version:'+key))
   if key not in seen:
    seen.add(key)
    out.append(f"INSERT INTO research_works(id,canonical_title,abstract,verification_status) VALUES({wid},{q(w['title'])},{q(w['abstract'])},'pending') ON CONFLICT(id) DO UPDATE SET canonical_title=excluded.canonical_title,abstract=excluded.abstract,updated_at=now();")
    # OpenAlex date is retained as supplied, not silently treated as journal issue date.
    out.append(f"INSERT INTO work_versions(id,work_id,version_key,title,abstract,version_type,doi,venue,release_year,release_date,landing_url) VALUES({vid},{wid},{q(w['id'])},{q(w['title'])},{q(w['abstract'])},'published',{q(w['doi'])},{q(w['venue'])},{q(w['year'])},{q(w['publication_date'])}::date,{q(w['url'])}) ON CONFLICT(id) DO UPDATE SET title=excluded.title,abstract=excluded.abstract,venue=excluded.venue,release_year=excluded.release_year,release_date=excluded.release_date,updated_at=now();")
   out.append(f"INSERT INTO openalex_work_records(openalex_id,work_id,version_id,payload) VALUES({q(w['id'])},{wid},{vid},{payload(w)}) ON CONFLICT(openalex_id) DO UPDATE SET payload=excluded.payload,in_scope=true,updated_at=now();")
   author=next((a for a in w['authors'] if a['id'] in r.get('openalex_author_ids',[]) or a['position']==w.get('faculty_author_position')),None)
   if author:out.append(f"INSERT INTO work_authors(version_id,author_position,name_raw,faculty_id,match_status) VALUES({vid},{author['position']},{q(author['name'])},{fid},'pending') ON CONFLICT(version_id,author_position) DO UPDATE SET faculty_id=excluded.faculty_id,name_raw=excluded.name_raw;")
 return out

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--projection-only',action='store_true');parser.add_argument('--faculty-ids-file');parser.add_argument('--research-only',action='store_true');args=parser.parse_args()
 cat=json.loads((BASE/'data/faculty_catalog.json').read_text())
 if args.faculty_ids_file:
  selected=set(json.loads(Path(args.faculty_ids_file).read_text()));cat={**cat,'faculty':[r for r in cat['faculty'] if r['id'] in selected]};assert len(cat['faculty'])==len(selected)
 out=['SET LOCAL search_path TO quant_mkt,public;']
 if not args.projection_only:out+=statements(cat)
 for r in cat['faculty']:
  projected=directory_payload(r)
  if args.research_only:
   fields=['research_works','keywords','keyword_source','keyword_aggregation','research_status','openalex_author_ids','research_checked_on']
   research={k:projected[k] for k in fields if k in projected}
   out.append(f"UPDATE directory_faculty_records SET payload=payload || {payload(research)},updated_at=now() WHERE faculty_id={q(r['id'])};")
  else:out.append(f"UPDATE directory_faculty_records SET payload={payload(projected)},updated_at=now() WHERE faculty_id={q(r['id'])};")
 excluded_ids={w['id'] for r in cat['faculty'] for w in json.loads((BASE/'data/openalex_collection/faculty'/(r['id']+'.json')).read_text()).get('policy_excluded_works',[])}
 if not args.projection_only and excluded_ids:
  out.append("UPDATE openalex_work_records o SET in_scope=false,updated_at=now() WHERE o.openalex_id IN ("+','.join(q(w) for w in sorted(excluded_ids))+") AND NOT EXISTS (SELECT 1 FROM work_authors a WHERE a.version_id=o.version_id);")
 if args.faculty_ids_file:
  out=[line.replace('ON CONFLICT(openalex_id) DO UPDATE SET payload=excluded.payload,in_scope=true,updated_at=now();','ON CONFLICT(openalex_id) DO UPDATE SET in_scope=true;') for line in out]
  for r in cat['faculty']:
   if not r.get('openalex_author_ids'):continue
   out.append(f"UPDATE faculty_identifiers SET verified_at=now() WHERE faculty_id={q(r['id'])} AND provider='openalex' AND external_id IN ({','.join(q(a) for a in r['openalex_author_ids'])});")
 sql='BEGIN; DO $research_import$ BEGIN\n'+'\n'.join(out)+'\nEND $research_import$; COMMIT;\n'
 sql+="SELECT json_build_object('faculty_sync',(SELECT count(*) FROM quant_mkt.faculty_openalex_sync),'works',(SELECT count(*) FROM quant_mkt.openalex_work_records),'faculty_with_research',(SELECT count(*) FROM quant_mkt.directory_faculty_records WHERE jsonb_array_length(payload->'research_works')>0))::text;"
 print(query(sql).splitlines()[-1])
if __name__=='__main__':main()

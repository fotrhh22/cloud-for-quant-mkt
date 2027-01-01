"""Export public catalog + sync metadata from Neon for an ephemeral Actions runner.
No CV text, API keys, raw web captures or git data commits are required.
"""
import json
from datetime import datetime,timezone
from openalex_client import ROOT
from neon_db import query

def bootstrap():
 sql="""SELECT json_build_object(
 'universities',(SELECT json_agg(payload ORDER BY scope_order) FROM quant_mkt.directory_universities),
 'faculty',(SELECT json_agg(payload ORDER BY faculty_id) FROM quant_mkt.directory_faculty_records),
 'sync',(SELECT json_agg(json_build_object('faculty_id',faculty_id,'status',status,'payload',payload)) FROM quant_mkt.faculty_openalex_sync),
 'conference_source_ids',(
   SELECT json_agg(DISTINCT r.payload->>'source_id')
   FROM quant_mkt.directory_faculty_records d
   CROSS JOIN LATERAL jsonb_array_elements(d.payload->'research_works') AS paper(work)
   JOIN quant_mkt.openalex_work_records r ON r.openalex_id = paper.work->>'id'
   WHERE r.payload->>'venue_type' = 'conference' AND r.payload->>'source_id' IS NOT NULL
 )
 )::text;"""
 data=json.loads(query(sql));faculty=data['faculty'] or [];universities=data['universities'] or [];assert faculty and universities,'Empty Neon baseline'
 audit={r['faculty_id']:r for r in data['sync'] or []};records=[]
 for f in faculty:
  old=audit.get(f['id'],{});r={**old.get('payload',{}),'faculty_id':f['id'],'name':f['name'],'university_id':f['university_id'],'author_ids':old.get('payload',{}).get('author_ids',f.get('openalex_author_ids',[])),'status':old.get('status',f.get('research_status','not_collected')),'research_works':f.get('research_works',[])}
  r.setdefault('identity_method','existing_catalog');r.setdefault('candidates',[]);r.setdefault('excluded_counts',{});records.append(r)
 cat={'schema_version':1,'built_from':'Neon baseline for scheduled refresh','checked_on':datetime.now(timezone.utc).date().isoformat(),'universities':universities,'faculty':faculty,'summary':{}}
 cat['conference_source_ids']=data.get('conference_source_ids') or []
 for folder in ['data/openalex_collection/faculty','data/openalex_publication_lookup','data/research_ai','data/refresh_runs']:(ROOT/folder).mkdir(parents=True,exist_ok=True)
 (ROOT/'data/faculty_catalog.json').write_text(json.dumps(cat,ensure_ascii=False)+'\n');(ROOT/'data/openalex_collection/results.json').write_text(json.dumps({'records':records},ensure_ascii=False)+'\n')
 return {'faculty':len(faculty),'universities':len(universities)}
if __name__=='__main__':print(json.dumps(bootstrap()))

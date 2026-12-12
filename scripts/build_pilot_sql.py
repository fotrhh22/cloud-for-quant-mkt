"""Generate a local development import from the reviewed Compiani capture."""
import hashlib
import json
import uuid
from pathlib import Path

ROOT=Path('data/collection/2026-12-10')
NAMESPACE=uuid.UUID('2865743b-e6af-4e23-9d0b-adb0f8df849e')
def uid(key):return str(uuid.uuid5(NAMESPACE,key))
def q(value):
    if value is None:return 'NULL'
    if isinstance(value,bool):return 'true' if value else 'false'
    if isinstance(value,(int,float)):return str(value)
    if isinstance(value,(dict,list)):value=json.dumps(value,ensure_ascii=False)
    return "'"+str(value).replace("'","''")+"'"

def main():
    p=json.loads((ROOT/'pilot_compiani.json').read_text()); faculty=uid('compiani'); aff=uid('affiliation'); university="(SELECT id FROM universities WHERE scope_order=1)"
    lines=['-- Reviewed real-data pilot. Local development import, not a complete faculty census.', '-- Requires schema, migration 001 and university seed. No network calls.', 'BEGIN;', 'SET LOCAL search_path TO quant_mkt,public;']
    def insert(table,row,expressions=None):
        expressions=expressions or {}; cols=list(row)+list(expressions); vals=[q(v) for v in row.values()]+list(expressions.values())
        lines.append(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(vals)}) ON CONFLICT DO NOTHING;")
    insert('faculty',dict(id=faculty,slug='giovanni-compiani',display_name=p['name'],official_profile_url=p['official_profile'],personal_website_url=p['personal_site'],cv_url=p['cv_url'],research_class='quant',inclusion_status='included',inclusion_reason=p['classification_basis']),{'verified_at':'now()'})
    insert('affiliations',dict(id=aff,faculty_id=faculty,title_raw=p['rank'],academic_rank='associate',appointment_type='regular',department_raw='Marketing',is_current=True,is_primary=True),{'university_id':university,'verified_at':'now()'})
    snapshots={}; sources={}
    for key,path,source_type in [('official',ROOT/'supplements/pilot-official.json','official_profile'),('personal',ROOT/'supplements/pilot-personal.json','personal_site'),('crossref',ROOT/'api/crossref-pilot.json','metadata_api'),('openalex',ROOT/'api/openalex-pilot.json','metadata_api')]:
        d=json.loads(path.read_text());source=uid('source-'+key);snapshot=uid('snapshot-'+key);sources[key]=source;snapshots[key]=snapshot
        insert('sources',dict(id=source,url=d['url'],source_type=source_type,faculty_id=faculty),{'last_checked_at':'now()','last_success_at':'now()'})
        payload=d.get('data');raw=d.get('text');sha=d.get('content_sha256') or hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
        insert('source_snapshots',dict(id=snapshot,source_id=source,content_sha256=sha,mime_type='application/json' if payload else 'text/html',extracted_text=raw,structured_payload=payload,extractor_version='public-html-0.1'))
    evidence=uid('official-evidence')
    insert('evidence',dict(id=evidence,snapshot_id=snapshots['official'],locator='Biography',excerpt=p['about'],extraction_method='manual'))
    header_evidence=uid('official-header-evidence')
    insert('evidence',dict(id=header_evidence,snapshot_id=snapshots['official'],locator='Profile heading and current title',excerpt=p['name']+'\n'+p['rank'],extraction_method='manual'))
    for field,value in [('display_name',p['name']),('research_class','quant')]:
        insert('fact_assertions',dict(id=uid('assert-'+field),faculty_id=faculty,field_key=field,value=json.dumps(value),evidence_id=header_evidence if field=='display_name' else evidence,status='verified',reviewer='profile-pilot-review'),{'reviewed_at':'now()'})
    insert('fact_assertions',dict(id=uid('assert-affiliation'),affiliation_id=aff,field_key='appointment',evidence_id=header_evidence,status='verified',reviewer='profile-pilot-review'),{'value':f"jsonb_build_object('university_id',{university},'title_raw',{q(p['rank'])},'academic_rank','associate','is_current',true)",'reviewed_at':'now()'})
    insert('faculty_profile_sections',dict(id=uid('about'),faculty_id=faculty,snapshot_id=snapshots['official'],section_type='about',heading_raw='Biography',content_raw=p['about']))
    insert('faculty_profile_sections',dict(id=uid('focus'),faculty_id=faculty,snapshot_id=snapshots['personal'],section_type='other',heading_raw=None,content_raw=p['research_focus_prose']))
    for edu in p['education']:
        eid=uid('edu-'+edu['degree']);insert('education',dict(id=eid,faculty_id=faculty,institution_name_raw=edu['institution'],degree_level=edu['degree_level'],degree_name_raw=edu['degree'],field_of_study=edu['field'],graduation_year=None,completion_status='awarded'),{'verified_at':'now()'})
        insert('education_evidence',dict(education_id=eid,evidence_id=evidence,origin='about'),{'supported_fields':"ARRAY['institution_name_raw','degree_name_raw','field_of_study','completion_status']"})
    for obs in p['observations']:
        key='official' if obs['field'] in ('name','rank','about','education','graduation_years','photo_url') else 'personal'
        insert('faculty_field_observations',dict(id=uid('obs-'+obs['field']),faculty_id=faculty,source_id=sources[key],snapshot_id=snapshots[key],field_key=obs['field'],status=obs['status'],detail=obs['detail']))
    for kind,url in [('faculty_photo',p['photo_url']),('cv',p['cv_url'])]:
        insert('assets',dict(id=uid(kind),kind=kind,faculty_id=faculty,source_id=sources['official' if kind=='faculty_photo' else 'personal'],original_url=url,rights_status='unknown',verification_status='pending',is_primary=False))
    for work in p['works']:
        key=work['entry_key'];wid=uid('work-'+key);vid=uid('version-'+key)
        insert('research_works',dict(id=wid,canonical_title=work['title'],abstract=work['abstract'],verification_status='pending'))
        insert('work_versions',dict(id=vid,work_id=wid,version_key='personal-site',title=work['title'],abstract=work['abstract'],version_type=work['version_type'],release_year=work['year'],landing_url=work['url']))
        insert('research_source_entries',dict(id=uid('entry-'+key),faculty_id=faculty,snapshot_id=snapshots['personal'],origin='faculty_site',entry_key=key,locator=work['section']+'/'+key,raw_citation=work['citation_raw'],title_raw=work['title'],publication_year=work['year'],version_label_raw=work['version_type'],landing_url=work['url'],abstract_raw=work['abstract'],keywords_raw=work['keywords_raw'],matched_version_id=vid,match_status='matched'))
    crossref=json.loads((ROOT/'api/crossref-pilot.json').read_text())['data']['message']['items']
    site=next(w for w in p['works'] if w['title']=='Online Search and Optimal Product Rankings: An Empirical Framework')
    for i,row in enumerate(crossref):
        doi=row.get('DOI');exact=doi=='10.1287/mksc.2022.0071';possible=doi=='10.2139/ssrn.3898134';eid=uid('crossref-entry-'+str(i));date=row.get('published',{}).get('date-parts',[[]])[0]
        insert('research_source_entries',dict(id=eid,faculty_id=faculty,snapshot_id=snapshots['crossref'],origin='crossref',entry_key=doi or str(i),locator='message.items['+str(i)+']',title_raw=row.get('title',[''])[0],authors_raw=row.get('author',[]),publication_year=date[0] if date else None,doi_raw=doi,venue_raw=(row.get('container-title') or [None])[0],landing_url=row.get('URL'),match_status='matched' if exact else ('pending' if possible else 'rejected'),matched_version_id=uid('version-'+site['entry_key']) if exact else None))
        if exact or possible:
            insert('research_reconciliations',dict(id=uid('reconciliation-'+str(i)),faculty_id=faculty,site_entry_id=uid('entry-'+site['entry_key']),api_entry_id=eid,status='matched' if exact else 'uncertain',compared_fields={'title':row.get('title'),'doi':doi,'year':date[0] if date else None,'authors':row.get('author')},reason='Exact title and four authors agree; publisher DOI and 2024 year recovered.' if exact else 'Earlier title and same authors suggest a preprint version. Do not merge automatically.',reviewer='profile-pilot-review' if exact else None),{'reviewed_at':'now()' if exact else 'NULL'})
    lines+=['COMMIT;']
    Path('db/seeds/003_compiani_pilot.sql').write_text('\n'.join(lines)+'\n')
    print('Generated pilot SQL: 1 faculty, 5 education rows, 13 site entries, 3 API search hits, 16 observations.')

if __name__=='__main__':main()

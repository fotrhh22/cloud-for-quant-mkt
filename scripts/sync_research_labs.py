"""Atomically sync the curated lab catalog and current faculty relationships to Neon.

Defaults to validation/dry-run; --execute writes only research-organization tables.
Credentials are read by neon_db and never printed or placed in command arguments.
"""
import argparse
import hashlib
import json
from neon_db import ROOT, query
from report_research_labs import CATALOG, validate, current_people


def q(value):
    return "'" + str(value).replace("'", "''") + "'"


def import_sql(data, digest):
    organizations = data['organizations']
    statements = ['BEGIN;', "SET LOCAL standard_conforming_strings=on;", (ROOT / 'db/migrations/010_research_organizations.sql').read_text()]
    ids = ','.join(q(o['id']) + '::uuid' for o in organizations)
    # Limit reconciliation to records owned by this catalog.
    statements.append(f"UPDATE quant_mkt.research_organizations SET is_active=false,updated_at=now() WHERE catalog_key='curated_labs' AND id NOT IN ({ids});")
    for org in organizations:
        if not isinstance(org.get('description_en'), str) or not org['description_en'].strip():
            raise ValueError('Every organization requires a reviewed English overview')
        statements.append(f"""DO $lab_university$ BEGIN
IF (SELECT count(*) FROM quant_mkt.directory_universities WHERE payload->>'id'={q(org['university_id'])})<>1 THEN
 RAISE EXCEPTION 'Research organization university mapping is missing or ambiguous';
END IF; END $lab_university$;
INSERT INTO quant_mkt.research_organizations(id,university_id,catalog_key,name,category,website_url,description_en,description_ko,description_source_url,university_relationship,checked_on,payload,is_active)
SELECT {q(org['id'])}::uuid,university_id,'curated_labs',{q(org['name'])},{q(org['category'])},{q(org['official_site_url'])},{q(org['description_en'])},{q(org['research_focus_ko'])},{q(org['research_focus_source_url'])},{q(org['university_relationship'])},{q(org['checked_on'])}::date,{q(json.dumps(org, ensure_ascii=False))}::jsonb,true
FROM quant_mkt.directory_universities WHERE payload->>'id'={q(org['university_id'])}
ON CONFLICT(id) DO UPDATE SET university_id=excluded.university_id,catalog_key=excluded.catalog_key,name=excluded.name,category=excluded.category,website_url=excluded.website_url,description_en=excluded.description_en,description_ko=excluded.description_ko,description_source_url=excluded.description_source_url,university_relationship=excluded.university_relationship,checked_on=excluded.checked_on,payload=excluded.payload,is_active=true,updated_at=now();""")
        statements.append(f"DELETE FROM quant_mkt.research_organization_faculty WHERE organization_id={q(org['id'])}::uuid;")
        for person in current_people(org):
            relations = [r for r in person['relationships'] if r['status'] == 'current']
            roles = sorted({r['role'] for r in relations})
            if not set(roles) <= set(data['faculty_link_policy']['current_roles']):
                raise ValueError('Non-current role cannot be imported as membership')
            sources = sorted({url for r in relations for url in r['source_urls']})
            statements.append(f"INSERT INTO quant_mkt.research_organization_faculty(organization_id,faculty_id,roles,source_urls,checked_on) VALUES({q(org['id'])}::uuid,{q(person['faculty_id'])}::uuid,ARRAY[{','.join(q(r) for r in roles)}]::text[],{q(json.dumps(sources))}::jsonb,{q(org['checked_on'])}::date);")
    statements += [f"INSERT INTO quant_mkt.research_organization_imports(content_sha256,organization_count,membership_count) VALUES({q(digest)},46,82) ON CONFLICT(content_sha256) DO NOTHING;", """DO $lab_counts$ BEGIN
IF (SELECT count(*) FROM quant_mkt.research_organizations WHERE catalog_key='curated_labs' AND is_active)<>46 OR
 (SELECT count(*) FROM quant_mkt.research_organization_faculty f JOIN quant_mkt.research_organizations o ON o.id=f.organization_id WHERE o.catalog_key='curated_labs' AND o.is_active)<>82 OR
 (SELECT count(DISTINCT f.faculty_id) FROM quant_mkt.research_organization_faculty f JOIN quant_mkt.research_organizations o ON o.id=f.organization_id WHERE o.catalog_key='curated_labs' AND o.is_active)<>71 THEN
 RAISE EXCEPTION 'Curated organization import count mismatch';
END IF; END $lab_counts$;""", 'COMMIT;', """SELECT json_build_object('organizations',(SELECT count(*) FROM quant_mkt.research_organizations WHERE is_active AND catalog_key='curated_labs'),'faculty_links',(SELECT count(*) FROM quant_mkt.research_organization_faculty f JOIN quant_mkt.research_organizations o ON o.id=f.organization_id WHERE o.is_active AND o.catalog_key='curated_labs'),'faculty_ids',(SELECT count(DISTINCT f.faculty_id) FROM quant_mkt.research_organization_faculty f JOIN quant_mkt.research_organizations o ON o.id=f.organization_id WHERE o.is_active AND o.catalog_key='curated_labs'))::text;"""]
    return '\n'.join(statements)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    raw = CATALOG.read_bytes()
    data = json.loads(raw)
    summary = validate(data)
    digest = hashlib.sha256(raw).hexdigest()
    sql = import_sql(data, digest)
    if not args.execute:
        print(json.dumps({'mode': 'dry_run', **summary, 'content_sha256': digest}))
        return
    print(query(sql).splitlines()[-1])


if __name__ == '__main__':
    main()

"""Import completed grounded Bio only; do not change faculty/research/assets."""
import argparse,json
from pathlib import Path
from neon_db import ROOT,query


def q(value):
    return "'"+str(value).replace("'","''")+"'"


def records():
    roster={f['id'] for f in json.loads((ROOT/'data/faculty_catalog.json').read_text())['faculty']}
    rows=[]
    for path in sorted((ROOT/'data/faculty_profiles').glob('*/profile-bio.json')):
        r=json.loads(path.read_text());b=r['bio']
        if r['faculty_id']!=path.parent.name or r['faculty_id'] not in roster:
            raise ValueError('Faculty ID mismatch')
        if not all(isinstance(b.get(k),str) and b[k].strip() for k in ('text_en','text_ko')) or not b.get('sources') or not b.get('grounding_metadata',{}).get('groundingSupports'):
            raise ValueError('Incomplete or ungrounded Bio')
        rows.append(r)
    if len({r['faculty_id'] for r in rows})!=len(rows):raise ValueError('Duplicate Bio')
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--expected',type=int,default=154);args=p.parse_args()
    rows=records()
    if len(rows)!=args.expected:raise ValueError(f'Expected {args.expected} completed records; found {len(rows)}')
    statements=[(ROOT/'db/migrations/008_faculty_biographies.sql').read_text()]
    for r in rows:
        b=r['bio'];payload=json.dumps(r,ensure_ascii=False)
        statements.append(f"INSERT INTO quant_mkt.faculty_biographies(faculty_id,text_en,text_ko,model,generated_at,payload) VALUES({q(r['faculty_id'])}::uuid,{q(b['text_en'])},{q(b['text_ko'])},{q(r['model'])},{q(r['generated_at'])}::timestamptz,{q(payload)}::jsonb) ON CONFLICT(faculty_id) DO UPDATE SET text_en=excluded.text_en,text_ko=excluded.text_ko,model=excluded.model,generated_at=excluded.generated_at,payload=excluded.payload,updated_at=now();")
    sql='BEGIN; DO $bio_import$ BEGIN\n'+'\n'.join(statements)+'\nEND $bio_import$; COMMIT;\n'
    sql+="SELECT json_build_object('biographies',count(*),'with_english',count(*) FILTER(WHERE length(text_en)>0),'with_korean',count(*) FILTER(WHERE length(text_ko)>0)) FROM quant_mkt.faculty_biographies;"
    if not args.execute:print(json.dumps({'records':len(rows),'mode':'dry_run','research_changes':False}));return
    print(query(sql).splitlines()[-1])


if __name__=='__main__':main()

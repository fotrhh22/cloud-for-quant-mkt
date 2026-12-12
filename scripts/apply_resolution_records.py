import json,hashlib
from pathlib import Path
from openalex_client import ROOT
OUT=ROOT/'data/openalex_resolution';COL=ROOT/'data/openalex_collection'
def main():
 data=json.loads((COL/'results.json').read_text());confirmed=set(json.loads((OUT/'confirmed_faculty_ids.json').read_text()));target={r['id'] for r in json.loads((OUT/'targets.json').read_text())};backup=OUT/'baseline_records.json'
 if not backup.exists():backup.write_text(json.dumps([r for r in data['records'] if r['faculty_id'] in target],ensure_ascii=False,indent=2))
 existing={a:r['faculty_id'] for r in data['records'] if r['faculty_id'] not in confirmed for a in r['author_ids']}
 for i,r in enumerate(data['records']):
  if r['faculty_id'] not in confirmed:continue
  updated=json.loads((OUT/'confirmed_records'/(r['faculty_id']+'.json')).read_text())
  assert updated['status']=='matched' and updated['identity_method']=='publication_reverse_verified'
  assert all(a not in existing for a in updated['author_ids'])
  data['records'][i]=updated;(COL/'faculty'/(r['faculty_id']+'.json')).write_text(json.dumps(updated,ensure_ascii=False,indent=2)+'\n')
 (COL/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 print('confirmed faculty applied locally',len(confirmed))
if __name__=='__main__':main()

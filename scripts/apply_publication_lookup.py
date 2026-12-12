"""Merge completed ID/name lookups and build a deduplicated conditional-AI queue."""
import json
from pathlib import Path
from openalex_client import ROOT
from reapply_openalex_venue_policy import filter_record
from publication_text_utils import review_input,input_hash
OUT=ROOT/'data/openalex_publication_lookup';COL=ROOT/'data/openalex_collection'
data=json.loads((COL/'results.json').read_text());lookups=json.loads((OUT/'results.json').read_text());new={r['faculty_id']:r for r in lookups['records']};policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());queue={}
backup=OUT/'previous_target_records.json'
if not backup.exists():backup.write_text(json.dumps([r for r in data['records'] if r['faculty_id'] in new],ensure_ascii=False,indent=2))
for i,r in enumerate(data['records']):
 if r['faculty_id'] in new:r=new[r['faculty_id']];data['records'][i]=r
 filter_record(r,policy)
 for w in r.get('conditional_ai_pending',[]):
  key=(w.get('doi') or w['id']).lower().removeprefix('https://doi.org/');item=queue.setdefault(key,{**review_input(w),'venue':w.get('venue'),'source_id':w.get('source_id'),'faculty_ids':[],'status':'pending','input_hash':input_hash(w,policy['conditional_ai_filter']['classifier_version']),'classifier_version':policy['conditional_ai_filter']['classifier_version']})
  if r['faculty_id'] not in item['faculty_ids']:item['faculty_ids'].append(r['faculty_id'])
 (COL/'faculty'/(r['faculty_id']+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
(COL/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');ai=ROOT/'data/research_ai';ai.mkdir(exist_ok=True);(ai/'pending_queue.json').write_text(json.dumps({'provider':policy['conditional_ai_filter']['provider'],'integration':policy['conditional_ai_filter']['integration'],'policy_version':policy['version'],'works':list(queue.values())},ensure_ascii=False,indent=2)+'\n');print(json.dumps({'updated_faculty':len(new),'conditional_ai_queue_unique':len(queue)}))

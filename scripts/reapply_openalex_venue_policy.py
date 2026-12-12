"""Reapply the current allowlist to saved records without new API calls."""
import json
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def filter_record(record,policy):
 from publication_text_utils import decision_for
 allowed={s for v in policy['journals'] for s in v['source_ids']};conditional={s for v in policy.get('conditional_journals',[]) for s in v['source_ids']};blocked={r['name'] for r in policy.get('excluded_journals',[])}
 original={w['id'] for w in record.get('research_works',[])};candidates={w['id']:w for w in record.get('policy_excluded_works',[])};candidates.update({w['id']:w for w in record.get('research_works',[])});kept=[];archive=[];removed=[];pending=[w for w in record.get('conditional_ai_pending',[]) if decision_for(w,(policy.get('conditional_ai_filter') or {}).get('classifier_version','marketing-text-v2'))['status'] not in {'include','exclude'}]
 for w in candidates.values():
  reason=None
  if w.get('source_id') in conditional:
   decision=decision_for(w,(policy.get('conditional_ai_filter') or {}).get('classifier_version','marketing-text-v2'))
   w['ai_decision']=decision
   if decision['status']=='include':pass
   else:
    reason='conditional_ai_excluded' if decision['status']=='exclude' else 'conditional_ai_pending'
    if reason=='conditional_ai_pending':pending.append(w)
  elif w.get('venue') in blocked or (w.get('venue_type')=='journal' and w.get('source_id') not in allowed):reason='venue_outside_allowlist'
  if reason:
   archived={**w,'excluded_by_policy_version':policy['version'],'exclusion_reason':reason};archive.append(archived)
   if w['id'] in original:removed.append(w)
  else:kept.append(w)
 record['research_works']=kept;record['research_count']=len(kept);record['policy_excluded_works']=archive;record['venue_policy_version']=policy['version'];record['conditional_ai_pending']=list({w['id']:w for w in pending}.values());return removed

def main():
 policy=json.loads((BASE/'data/openalex_venue_policy.json').read_text());root=BASE/'data/openalex_collection';data=json.loads((root/'results.json').read_text());changes=[]
 for r in data['records']:
  removed=filter_record(r,policy)
  if removed:changes.append({'faculty_id':r['faculty_id'],'name':r['name'],'removed_works':removed})
  p=root/'faculty'/(r['faculty_id']+'.json')
  if p.exists():
   cached=json.loads(p.read_text());filter_record(cached,policy);p.write_text(json.dumps(cached,ensure_ascii=False,indent=2)+'\n')
 for p in (BASE/'data/openalex_resolution/confirmed_records').glob('*.json'):
  r=json.loads(p.read_text());filter_record(r,policy);p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 (root/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');report={'policy_version':policy['version'],'affected_faculty':len(changes),'removed_faculty_work_links':sum(len(r['removed_works']) for r in changes),'removed_unique_work_ids':sorted({w['id'] for r in changes for w in r['removed_works']}),'changes':changes}
 (root/'venue_policy_changes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['changes','removed_unique_work_ids']}))
if __name__=='__main__':main()

"""Apply the permissive text gate to the saved 93-work cohort, offline."""
import collections,gzip,json
from pathlib import Path
from openalex_client import ROOT
from text_research_filter import classify,VERSION
from collect_openalex_research import doi,abstract,venue_for
from collect_research_id_or_name import names_for
from investigate_name_only import name_matches
from reapply_openalex_venue_policy import filter_record
OUT=ROOT/'data/research_text_filter'
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
 OUT.mkdir(exist_ok=True);qp=ROOT/'data/research_ai/pending_queue.json';original=OUT/'source_queue.json'
 if not original.exists():save(original,json.loads(qp.read_text()))
 queue=json.loads(original.read_text());works=queue['works'];wanted={w['id'] for w in works};raw={};policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());data=json.loads((ROOT/'data/openalex_collection/results.json').read_text());people={f['id']:f for f in json.loads((ROOT/'data/faculty_catalog.json').read_text())['faculty']}
 existing={w['id'] for r in data['records'] for w in r.get('policy_excluded_works',[])+r['research_works']}
 for p in ((ROOT/'data/openalex_collection/cache').glob('*.json.gz') if wanted-existing else []):
  d=json.loads(gzip.decompress(p.read_bytes()));items=d.get('results',[]) if isinstance(d,dict) else []
  if isinstance(d,dict) and d.get('id') in wanted:items=items+[d]
  for w in items:
   if w.get('id') in wanted and w.get('authorships'):raw[w['id']]=w
 baseline_path=OUT/'before_records.json';baseline={r['faculty_id']:r for r in json.loads(baseline_path.read_text())} if baseline_path.exists() else {}
 decisions=[{**w,'decision':classify(w)} for w in works];targets={i for w in works for i in w['faculty_ids']};changed=[];plans={}
 for r in data['records']:
  fid=r['faculty_id']
  if fid not in targets:continue
  candidates={w['id']:w for w in r.get('policy_excluded_works',[])+r['research_works']}
  for w in works:
   if fid not in w['faculty_ids']:continue
   if w['id'] in candidates:
    candidates[w['id']].update(title=w['title'],abstract=w.get('abstract'));continue
   rw=raw.get(w['id']);assert rw,('missing_saved_raw_work',w['id'])
   ids=r['author_ids'];authors=[{'id':a.get('author',{}).get('id'),'name':a.get('raw_author_name') or a.get('author',{}).get('display_name') or 'Unknown','position':i} for i,a in enumerate(rw['authorships'],1)]
   matched=[a for a in authors if a['id'] in ids] or [a for a in authors if any(name_matches(n,a['name']) for n in names_for(people[fid]))];assert matched,('missing_matching_byline',fid,w['id'])
   candidates[w['id']]={**w,'doi':doi(rw.get('doi')) or None,'year':rw.get('publication_year'),'publication_date':rw.get('publication_date'),'type':'published','openalex_type':rw['type'],'venue_type':'journal','source_name':w['venue'],'url':rw.get('doi') or w['id'],'abstract':w.get('abstract'),'authors':authors,'faculty_author_position':matched[0]['position'],'identity_evidence':{'method':'author_id' if ids else 'printed_name','affiliation_filter':False,'homonym_filter':False},'raw_work_ids':[w['id']]}
  r['research_works']=[candidates[w['id']] for w in r['research_works']];r['policy_excluded_works']=list(candidates.values());before=len(baseline.get(fid,r)['research_works']);filter_record(r,policy);r['research_works'].sort(key=lambda w:(w.get('year') or 0,w.get('publication_date') or ''),reverse=True);changed.append({'faculty_id':fid,'name':r['name'],'before':before,'after':len(r['research_works'])});plans[fid]=r
 assert len(decisions)==93 and len(targets)==29
 backup=OUT/'before_records.json'
 if not backup.exists():save(backup,[r for r in json.loads((ROOT/'data/openalex_collection/results.json').read_text())['records'] if r['faculty_id'] in targets])
 save(ROOT/'data/openalex_collection/results.json',data)
 for fid,r in plans.items():save(ROOT/'data/openalex_collection/faculty'/f'{fid}.json',r)
 # Preserve consistency when the existing lookup merge is run again.
 lp=ROOT/'data/openalex_publication_lookup/results.json';lookup=json.loads(lp.read_text())
 lookup['records']=[plans.get(r['faculty_id'],r) for r in lookup['records']]
 for r in lookup['records']:save(lp.parent/f"{r['faculty_id']}.json",r)
 lookup['policy_version']=policy['version'];lookup['summary']['published_links']=sum(len(r['research_works']) for r in lookup['records']);lookup['summary']['ai_pending_links']=0;save(lp,lookup)
 for w in queue['works']:w['status']=classify(w)['status'];w['classifier_version']=VERSION;w['input_hash']=classify(w)['input_hash']
 queue.update(provider='none',integration='deterministic_text_rules',policy_version=policy['version'],note='Legacy filename; all records resolved, status identifies include/exclude.');save(qp,queue)
 summary={'total':len(works),'status_counts':dict(collections.Counter(d['decision']['status'] for d in decisions)),'reason_counts':dict(collections.Counter(d['decision']['reason'] for d in decisions)),'included_faculty_work_links':sum(len(w['faculty_ids']) for w in works if classify(w)['status']=='include'),'affected_faculty':len(targets),'ai_calls':0,'network_collection_calls':0}
 save(OUT/'results.json',{'summary':summary,'works':decisions,'faculty_changes':changed});save(OUT/'faculty_ids.json',sorted(targets))
 lines=['# 종합 저널 텍스트 필터 결과','','AI·동명이인 검사 없이 제목·초록만 사용. 마케팅·행동·방법론 신호 우선 통과, 초록이 없으면 제목에 기존 긍정 표현이 있을 때만 통과. 초록이 있는 애매한 경우 통과. 연결 신호 없는 명백한 자연과학은 제외. 원문 삭제 없음.','',json.dumps(summary,ensure_ascii=False),'','| 판정 | 이유 | 제목 |','| --- | --- | --- |']
 for w in decisions:lines.append(f"| {w['decision']['status']} | {w['decision']['reason']} | {w['title']} |")
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()

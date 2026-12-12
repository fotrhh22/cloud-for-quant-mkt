"""Offline final checks: cross-faculty ID collisions and conservative publication dedup."""
import collections,gzip,json
from pathlib import Path
from collect_openalex_research import ROOT,OUT,titlekey,venue_for,institution_matches

def main():
 path=OUT/'results.json';data=json.loads(path.read_text());policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());owners=collections.defaultdict(list)
 for r in data['records']:
  for aid in r['author_ids']:owners[aid].append(r['faculty_id'])
 conflicts={aid:ids for aid,ids in owners.items() if len(set(ids))>1}
 universities={u['id']:u['name'] for u in json.loads((ROOT/'data/faculty_catalog.json').read_text())['universities']}
 author_profiles={}
 for p in list((OUT/'cache').glob('*.json.gz'))+list((ROOT/'data/openalex_pilot').glob('*-authors.json')):
  if p.stat().st_size>100000:continue
  d=json.loads(gzip.decompress(p.read_bytes())) if p.suffix=='.gz' else json.loads(p.read_text())
  for a in d.get('results',[]):
   if a.get('id','').startswith('https://openalex.org/A') and 'last_known_institutions' in a:author_profiles[a['id']]=a
 for r in data['records']:
  if r.get('identity_method')=='exact_name_and_institution' and not any(any(institution_matches(universities[r['university_id']],i['display_name']) for i in author_profiles.get(aid,{}).get('last_known_institutions') or []) for aid in r['author_ids']):
   r['status']='needs_author_review';r['identity_note']='Only historical affiliation matched without publication evidence';r['held_research_works']=r['research_works'];r['research_works']=[];r['author_ids']=[]
  if any(a in conflicts for a in r['author_ids']):
   r['status']='shared_author_id_needs_review';r['held_research_works']=r['research_works'];r['research_works']=[];r['author_ids']=[]
  merged={};titlegroups={}
  for w in r['research_works']:
   if (w.get('doi') or '').startswith(('10.2139/','10.3386/','10.48550/arxiv.')):
    r['excluded_counts']['working_paper_or_preprint_doi']=r['excluded_counts'].get('working_paper_or_preprint_doi',0)+1;continue
   key='doi:'+w['doi'] if w.get('doi') else w['id']
   authors=','.join(sorted(a['id'] or a['name'] for a in w['authors']))
   tk=titlekey(w['title'])+'|'+authors+'|'+w['venue']
   if len(titlekey(w['title']).split())>=4 and tk in titlegroups:
    original=merged[titlegroups[tk]];original['raw_work_ids']=sorted(set(original['raw_work_ids']+w['raw_work_ids']))
    if not original['abstract'] and w['abstract']:original['abstract']=w['abstract'];original['abstract_source_work_id']=w['id']
    original.setdefault('alternate_dois',[])
    if w.get('doi') and w['doi']!=original.get('doi'):original['alternate_dois'].append(w['doi'])
   else:merged[key]=w;titlegroups[tk]=key
  r['research_works']=list(merged.values());r['research_count']=len(r['research_works'])
 records=data['records'];summary={'faculty_total':len(records),'status_counts':dict(collections.Counter(r['status'] for r in records)),'faculty_with_research':sum(bool(r['research_works']) for r in records),'faculty_without_research':sum(not r['research_works'] for r in records),'faculty_work_links':sum(len(r['research_works']) for r in records),'unique_works':len({w['doi'] or w['id'] for r in records for w in r['research_works']}),'journal_work_links':sum(w['venue_type']=='journal' for r in records for w in r['research_works']),'conference_work_links':sum(w['venue_type']=='conference' for r in records for w in r['research_works']),'with_abstract':sum(bool(w['abstract']) for r in records for w in r['research_works']),'quarantined_work_links':sum(len(r.get('quarantined_works',[])) for r in records),'shared_author_id_collisions':len(conflicts),'all_raw_pages_complete':all(c['paging']['complete'] for r in records for c in r['candidates'] if c['author_id'] in r['author_ids'])}
 data['summary']=summary;data['cross_faculty_author_id_conflicts']=conflicts;path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 lines=['# 전체 교수 OpenAlex 출판 연구 수집','', '게재처: data/openalex_venue_policy.json. 기간 제한 없음. 워킹페이퍼·프리프린트 제외. OpenAlex 날짜는 공식 학술지 권·호 발행일과 다를 수 있음.','', '## 집계','']+[f'- {k}: {v}' for k,v in summary.items()]+['','## 교수별 결과','', '| 대학 | 교수 | 상태 | 저자 ID | 출판 연구 수 |','|---|---|---|---|---:|']
 for r in records:lines.append(f"| {r['university_id']} | {r['name']} | {r['status']} | {', '.join(r['author_ids'])} | {r['research_count']} |")
 lines+=['','## 제한','', '- Author ID 연결은 원문 논문 제목·DOI 대조 또는 이름·소속 대조에 기반한 자동 판정이며 수동 검증 완료를 뜻하지 않음.','- 저자 후보를 찾지 못한 경우를 연구물이 없는 교수로 간주하지 않음.','- 허용 목록 밖의 출판 연구, 워킹페이퍼, 학회명이 식별되지 않는 공통 논문집은 화면에서 제외.','- 원본 API 응답은 cache/*.json.gz, 교수별 조회·필터 근거는 faculty/*.json에 보관.','- AI 요약·공통 키워드 분류는 별도 단계이며 이 수집에서 생성하지 않음.']
 (OUT/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()

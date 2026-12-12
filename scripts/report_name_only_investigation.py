import json
from pathlib import Path
from collect_openalex_research import ROOT,norm,doi
OUT=ROOT/'data/openalex_name_only'
EXTRA={'Sanjay Dhar':['Sanjay K Dhar'],'John Hauser':['John R Hauser'],'Tai Lam':['H Tai Lam'],'Peter Lee':['Peter S Lee']}
def main():
 data=json.loads((OUT/'results.json').read_text());targets=data['records'][:20]
 positives={r['name']:r['matched_works'] for r in json.loads((ROOT/'data/openalex_resolution/reverse_matches.json').read_text())}
 for r in data['records']:
  allowed={norm(s) for s in r['variants']+EXTRA.get(r['name'],[])}
  strict=[w for w in r['works'] if any(norm(a['name']) in allowed for a in w['matched_authors'])]
  r['strict_printed_name_count']=len(strict)
  r['strict_work_ids']=[w['id'] for w in strict]
  known=positives.get(r['name'],[]);known_ids={w['id'] for w in known};known_dois={doi(w.get('doi')) for w in known if w.get('doi')}
  r['reference_overlap_count']=sum(w['id'] in known_ids or bool(w.get('doi') and doi(w['doi']) in known_dois) for w in r['works'])
 data['summary'].update({'with_results_strict_printed_names':sum(bool(r['strict_printed_name_count']) for r in targets),'strict_candidate_links':sum(r['strict_printed_name_count'] for r in targets),'currently_unresolved_with_strict_results':sum(r['current_status']!='matched' and bool(r['strict_printed_name_count']) for r in targets),'unresolved_without_results':[r['name'] for r in targets if r['current_status']!='matched' and not r['expanded_name_count']],'scope':'50 approved journals and 5 already-identified conference source IDs; all dates; preprints excluded','strict_name_rule':'Exact normalized printed name, roster names and documented variants; no affiliation or identity filtering'})
 lines=['# 소속·동명이인 검증을 생략한 이름 기반 수집 실험','', '실험 대상: 최초 보류 교수 20명 + Bradley Shapiro 대조군 1명. Neon·프론트엔드·정식 catalog는 변경하지 않음.','', '## 조건','', '- Author ID를 사용하지 않고 `raw_author_name.search`로 실제 논문 저자 표기 검색.','- 현재·과거 소속을 포함 조건으로 사용하지 않음.','- 기존 50개 저널 Source ID와 이미 식별한 학회 Source ID 5개로 게재처 제한. 기간 제한 없음.','- 워킹페이퍼·프리프린트·철회 연구 제외.','- 기본: 이름 구성 단어+성 일치, 중간 이름 허용. 별도 비교: 문서화된 이름 변형을 포함한 완전 표기 일치.','- 후보 수는 정확한 본인 논문 수가 아니며, 추가분 전체를 오탐으로 간주하지 않음.','', '## 결과','']+[f'- {k}: {v}' for k,v in data['summary'].items()]+['','| 교수 | 현재 반영 출판 연구 | 이름 구성 일치 후보 | 완전 표기 일치 후보 | 저자 ID 없는 후보 |','|---|---:|---:|---:|---:|']
 for r in targets:lines.append(f"| {r['name']} | {r['current_published_count']} | {r['expanded_name_count']} | {r['strict_printed_name_count']} | {r['null_author_id_count']} |")
 examples=[]
 selected={'Yi Zhu':['Bistable regulation of adipocyte heterogeneity governs thermogenesis'],'Weiqing Zhang':['Covalent phytobilin adducts of GUN4 implicate a photoprotective mechanism in chlorophyll biosynthesis'],'Qiaochu Wang':['Characterization of a thermostable Cas13 enzyme for one-pot detection of SARS-CoV-2'],'Bobby Zhou':['Beyond statistical thresholds: Mapping sequential ATN cascade transitions via brain structural topography in Alzheimer’s disease']}
 lines+=['','## 완전 표기 일치에서도 남는 타 분야 후보 사례','']
 for name,titles in selected.items():
  r=next(x for x in targets if x['name']==name)
  for w in r['works']:
   if w['title'] in titles:
    examples.append({'faculty':name,**w,'strict_name_match':w['id'] in r['strict_work_ids']});lines.append(f"- {name}: {w['title']} — {w['venue']}, {w['year']}. 저자 표기: {', '.join(a['name'] for a in w['matched_authors'])}. {w['doi'] or w['id']}")
 data['off_topic_examples']=examples
 (OUT/'results.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');(OUT/'REPORT.md').write_text('\n'.join(lines)+'\n')
 print(json.dumps(data['summary'],ensure_ascii=False))
 for r in targets:print(r['name'],r['current_published_count'],r['expanded_name_count'],r['strict_printed_name_count'],r['reference_overlap_count'])
if __name__=='__main__':main()

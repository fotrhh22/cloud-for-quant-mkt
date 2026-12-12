"""Report availability using existing HTML only. Never requests a URL or mutates faculty records."""
import json
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'data/collection/2026-12-11/html_collection'
FIELDS=['about','education','research_interests','works']
# Reviewed against the saved HTML. Keep related source labels distinct.
MISSES={
 'about':{
  'Kwabena Donkor':('Research Statement','.research-statement-content'),
  'Wesley Hartmann':('Research Statement','.research-statement-content'),
  'Yanhao Wei':('Unlabelled introduction','p'),
  'Yingkang Xie':('Unlabelled first-person introduction','p'),
  'Meng Liu':('Unlabelled first-person introduction','p'),
  'Xiang Hui':('Unlabelled first-person introduction','p')},
 'education':{
  'Guangying Chen':('Degree evidence in introduction','p'),
  'Yanhao Wei':('Degree evidence in profile','p'),
  'Yingkang Xie':('Degree evidence in introduction','p'),
  'Jason Choi':('Degree evidence in profile header','.col-600-6'),
  'Roland Rust':('Degree evidence in profile','p')},
 'research_interests':{},
 'works':{
  'Tai Lam':('Research','#pane-tab-research'),
  'Robert Zeithammer':('REFEREED PUBLICATIONS / OTHER PUBLICATIONS','strong'),
  'Yong Liu':('Selected Recent Publications','strong'),
  'Mrinal Ghosh':('Selected Recent Publications','strong'),
  'Nooshin Warren':('Publications / Working Papers','strong')}
}
EXPERTISE={'Franco Berbeglia','Daisy Dai','Guofang Huang','Wooyong Jo','Qiang Liu','Federico Rossi','Ankit Sisodia','Ting Zhu'}
NAMES={1:'Chicago Booth',2:'UPenn Wharton',3:'Northwestern Kellogg',4:'Stanford GSB',5:'MIT Sloan',7:'Yale SOM',8:'Duke Fuqua',9:'NYU Stern',10:'Berkeley Haas',12:'UCLA Anderson',15:'Cornell Johnson',16:'Rochester Simon',18:'Washington Foster',19:'UNC Kenan-Flagler',20:'USC Marshall',22:'WashU Olin',24:'Maryland Smith',25:'Purdue Daniels',26:'UCSD Rady',27:'Penn State Smeal',29:'Florida Warrington',30:'Ohio State Fisher',31:'Texas A&M Mays',32:'Illinois Gies',33:'Indiana Kelley',34:'Arizona Eller',35:'Boston Questrom'}
NOTES={
 1:'독립 관심분야/논문 목록은 교수별 차이. 개인 사이트·CV 링크와 구분.',
 2:'18명 모두 독립 Research Interests 항목 미추출. Overview의 연구 설명 및 Research 연구물과 구분.',
 3:'12명 Research 패널이 저장 HTML에서 비어 있음. 본문만으로 사이트 전체 미제공 또는 동적 로딩 여부 확정 불가.',
 4:'2명 Research Statement를 소개로 못 잡음. 독립 Research Interests와는 별도 라벨.',
 5:'독립 Research Interests 대신 소개에 연구 방향 설명. Academic Groups/Area는 별도 항목.',
 7:'학력·연구물은 교수별 일부 미확인.',
 8:'7명 모두 개별 연구물 목록 미추출. 확인한 페이지는 소개·관심분야 및 CV/개인 사이트 중심.',
 9:'8명 연구물 미추출. 예: Eva Ascarza는 개인 사이트 링크 제공.',
 12:'Tai Lam의 Research 탭, Robert Zeithammer의 대문자 publication 라벨을 추출기가 놓침. 소개 속 연구 방향과 독립 관심분야는 구분.',
 15:'8명 연구물 목록 미추출. 확인한 프로필에는 CV/개인 사이트 링크 제공. Omid Rafieian은 학력·Expertise 중심이며 소개 미확인.',
 16:'Kristina Brecko/Ali Goli는 소개 대신 관심분야·연구물 중심. 학력은 일부 미확인.',
 18:'9명 모두 별도 소개 미확인. Education/Expertise/Current Research/Selected Publications 중심.',
 19:'13명 개별 연구물 목록 미추출. News & Research는 개별 논문 목록과 구분. CV 링크 등 별도 자료 있음.',
 20:'Yanhao Wei 소개와 학력, Guangying Chen 학력을 놓침. 이름/문단 조건이 원인.',
 22:'1인칭 소개 3명과 Yingkang Xie 학력을 놓침. Baojun Jiang 등은 구조화된 학력·전문분야·연구물 중심.',
 24:'Jason Choi 헤더 학력 및 Roland Rust 학력 근거를 놓침. 다수 독립 관심분야 없음; 소개의 연구 설명과 구분.',
 25:'Area(s) of Expertise 8명을 놓침. Research Interests로 자동 재명명하면 안 됨. 교수별 소개·연구물 제공 차이.',
 26:'일부는 소개·Research Areas 및 CV/개인 사이트 중심.',
 27:'교수별 관심분야·연구물 입력 차이. 본문에서 미확인인 항목은 미제공으로 확정하지 않음.',
 29:'Woochoel Shin은 구조화된 연락처·전문분야·학력 중심, 소개 미확인.',
 30:'Mingyung Kim은 직급·연락처·개인 사이트·강의 중심. 해당 HTML에서 소개·학력 미확인.',
 31:'7명 연구물 목록 미추출. 다른 교수는 details 형태 연구물 제공하므로 대학 전체 미제공으로 볼 수 없음.',
 32:'3명 소개 미확인. Nathan Yang은 학력·경력·연구물·관심분야 중심.',
 33:'6명 소개 미확인, 일부는 학력·전문분야 중심. 별도 3명 404는 제공 여부 판단 불가.',
 34:'strong 태그의 비표준 publication 라벨을 최소 3명 놓침.',
 35:'2명 소개/학력 미확인. 8명 독립 Research Interests 미추출; 나머지 소개 문장의 연구 설명과 구분.'}

def main():
 report=json.loads((ROOT/'roster_report.json').read_text()); school_rows=defaultdict(list); details=[]
 for r in report['results']:
  school_rows[r['school']].append(r)
  if r['status']=='failed':continue
  for field in FIELDS:
   present=(r['fields']['education'] or r['fields']['education_mentions_in_about']) if field=='education' else r['fields'][field]
   if present:continue
   name=r['name']; status='not_confirmed_in_saved_html'; label=None; selector=None
   if name in MISSES[field]:status='confirmed_extractor_miss';label,selector=MISSES[field][name]
   elif field=='research_interests' and name in EXPERTISE:status='related_expertise_field_missed';label='Area(s) of Expertise';selector='h3'
   elif field=='works' and r['school']==3:status='empty_research_panel_in_saved_html';label='Research';selector='.accordion__panel'
   details.append({'school':r['school'],'university':NAMES[r['school']],'name':name,'field':field,'status':status,
    'source_label':label,'selector_or_locator':selector,'source_url':r['url'],
    'saved_html':str((ROOT/f"raw/{r['key']}.html.gz").relative_to(BASE))})
 summary=[]
 for school,rows in sorted(school_rows.items()):
  ok=[r for r in rows if r['status']!='failed'];fields={}
  for f in FIELDS:
   ds=[d for d in details if d['school']==school and d['field']==f]
   fields[f]={'initially_extracted':len(ok)-len(ds),'missing_statuses':dict(Counter(d['status'] for d in ds))}
  summary.append({'school':school,'university':NAMES[school],'html_pages':len(ok),'fetch_failed':len(rows)-len(ok),'fields':fields,'notes':NOTES.get(school,'네 항목 모두 기존 추출 결과에 있음.')})
 result={'scope':'27 HTML universities; saved HTML only; no new network requests','pages':report['identity_confirmed'],
  'limitations':['not_confirmed_in_saved_html is NOT proof of university-wide non-provision.',
   'Linked CVs/personal sites and JavaScript execution were not inspected.',
   'Counts are a conservative audit of previous missing fields, not a full re-extraction or normalization.',
   'Expertise and Research Statement remain distinct source labels.'],
  'confirmed_misses':{f:sum(d['field']==f and d['status']=='confirmed_extractor_miss' for d in details) for f in FIELDS},
  'related_expertise_misses':len(EXPERTISE),'universities':summary,'details':details}
 (ROOT/'availability_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 lines=['# 저장 HTML 기준 미추출 항목 조사','',
  '범위: 일반 HTML 27개 대학, 확보된 교수 페이지 248개. 404인 3명은 제공 여부 판정에서 제외. 새 웹 요청/브라우저/CV 다운로드 없이 저장된 HTML만 확인했다.',
  '', '이전 수집 결과의 빈 값은 사이트 미제공을 뜻하지 않는다. 원문에 존재함을 확인한 누락과, 저장 HTML에서 확인되지 않은 항목을 구분한다. 후자는 대학 전체 미제공 확정이 아니다.',
  '', '## 원문에 있음이 확인된 누락','',
  '| 항목 | 확인된 누락 |', '|---|---|']
 for f,label in [('about','소개/연구 소개'),('education','학력 근거'),('works','연구물')]:
  ds=[d for d in details if d['field']==f and d['status']=='confirmed_extractor_miss']
  lines.append(f"| {label} | "+'; '.join(f"{d['university']}: {d['name']} ({d['source_label']})" for d in ds)+' |')
 lines+=['| 관련 전문분야 | Purdue 8명: Area(s) of Expertise. Research Interests와 원문 라벨을 구분해야 함. |','',
  '## 대학별 원래 미추출 인원 및 판정','',
  '숫자는 보완 전 미추출 인원이다. 학력은 별도 영역과 소개 속 학위 근거를 합쳐 계산했다. 판정 내용에 있는 확정 누락도 포함한다.','',
  '| 대학 | 확보 HTML | About | 학력 | 관심분야 | 연구물 | 확인 내용 |','|---|---:|---:|---:|---:|---:|---|']
 for s in summary:
  missing=[len([d for d in details if d['school']==s['school'] and d['field']==f]) for f in FIELDS]
  lines.append('| '+s['university']+' | '+str(s['html_pages'])+' | '+' | '.join(map(str,missing))+' | '+s['notes']+' |')
 lines+=['','## 교수별 보완 목록','',
  '`미확인`은 이 HTML에서 확인되지 않았다는 뜻이며, 사이트 전체 미제공을 확정하지 않는다.','',
  '| 대학 | 교수 | 항목 | 판정 |','|---|---|---|---|']
 labels={'about':'About','education':'학력','research_interests':'관심분야','works':'연구물'}
 statuses={'not_confirmed_in_saved_html':'저장 HTML에서 미확인','confirmed_extractor_miss':'원문 존재 / 추출 누락','related_expertise_field_missed':'관련 Expertise 원문 존재 / 라벨 매핑 누락','empty_research_panel_in_saved_html':'Research 패널 비어 있음 / 렌더링 후 제공 여부 미확인'}
 for d in sorted(details,key=lambda d:(d['school'],d['name'],d['field'])):
  lines.append(f"| {d['university']} | [{d['name']}]({d['source_url']}) | {labels[d['field']]} | {statuses[d['status']]} |")
 target=BASE/'docs/HTML_AVAILABILITY_AUDIT.md';target.write_text('\n'.join(lines)+'\n')
 print(json.dumps({'confirmed_misses':result['confirmed_misses'],'related_expertise_misses':len(EXPERTISE),'missing_entries_reviewed':len(details),'report':str(target.relative_to(BASE))},ensure_ascii=False))
if __name__=='__main__':main()

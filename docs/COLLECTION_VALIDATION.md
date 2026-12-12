# 35개교 교수 수집·필드 검증 결과

## 2026-12-11 명단 보완

현재 기준은 **CB를 제외한 마케팅 정규 교수를 Quant에 포함(Strategy 포함)**하는 것이다. Hybrid 중간 분류와 별도 방법론 입증 보류는 사용하지 않는다. 현재 소속·직급을 확인한 포함 교수 331명을 [최신 명단](../data/collection/2026-12-10/verification/ROSTER.md), [CSV](../data/collection/2026-12-10/verification/reviewed_roster.csv), [출처 포함 JSON](../data/collection/2026-12-10/verification/verified_roster.json)에 저장했다. 각 행의 인용문이 실제 수집 파일에 있는지 검증했다. 학교별 전수 누락 없음까지 인증한 상태와는 구분한다.

OpenAlex의 원본 JSON 메타데이터를 뜻했던 ‘API 원문’은 논문 본문/PDF를 의미하지 않는다. 외부 연구물 API 및 학교 사이트와의 대조 방식은 [OpenAlex 기준](OPENALEX.md)에 정리했다. 아래는 초기 수집 당시의 기록이며 최신 포함 수가 아니다.

## 초기 수집 기록 — 2026-12-10

확인일: 2026-12-10. **35개교 전체를 조사 대상으로 다뤘지만, Quant 교수 전수 명단 확정은 아직 완료하지 않았다.** 수집과 분류 승인, 대학별 전수 완료를 구별한다. 명단에 없는 교수는 부적격이나 부재를 뜻하지 않는다.

## 교수 명단 수집 결과

- 프로필 후보 URL 수집 시도: 816개. 인물 아닌 링크, 다른 전공, 학생·명예·강의교수도 원문 감사 대상으로 포함했다.
- HTML 수신: 723개. HTTP 오류 84개, 연결 등 오류 3개, PDF 등 HTML 아닌 응답 6개.
- 분야 검토 후보: 276개 대학-인물 레코드 / 35개교. 서로 다른 대학에 같은 인물이 남아 있을 수 있어 고유 교수 수가 아니다.
- 연구 분야 근거 검토: 12개, 상세 파일럿 검토: 1개, 명시적 제외: 1개. 나머지는 분야·직급·재직 검토 대기다.
- 대학별 전수 완료: 0/35. 서비스용 DB 공개 승인 데이터는 Compiani 파일럿 1명뿐이다.

[대학별 검토 명단](../data/collection/2026-12-10/ROSTER_REVIEW.md), [CSV](../data/collection/2026-12-10/quant_faculty_review.csv), [근거·충돌 포함 JSON](../data/collection/2026-12-10/quant_faculty_review.json).

목록 검토 후보는 사람 이름을 실제 원문·공식 검색 결과에서 찾았다는 의미다. 연구 분야 판정, 현재 소속 및 정규 Assistant/Associate/Full 직급은 별도 근거가 필요하다. `research_evidence_reviewed`도 현재 소속까지 공개 승인했다는 뜻이 아니다. Asian 여부나 교수 비교 항목은 수집하지 않았다.

## 35개교 각각 1명 필드 확인

아래 표의 `탐지`는 HTML에서 관련 표제/문구를 찾은 결과이며 수동 확정 값이 아니다. `미탐지`는 정보가 없다는 결론이 아니다. 동적 본문, 개인 사이트, CV에 추가 정보가 있을 수 있다. 일부 학교는 HTTP 접근 차단 또는 본문 누락으로 공식 페이지의 검색 색인에서 추가 확인했다. 색인 정보는 최신 화면과 다를 수 있다.

| # | 학교 | 점검 인물 | 확인 경로 | 학력 | 관심분야 / 연구 설명 | 연구물 | 사진 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Booth | Giovanni Compiani | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 2 | Wharton | Peter Fader | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 3 | Kellogg | Florian Zettelmeyer | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 4 | GSB | Sridhar Narayanan | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 5 | Sloan | John Hauser | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 6 | Columbia Business School | Asim Ansari | 공식 색인 추가 확인 | 확인 | 확인 | 확인 | 참조 확인 |
| 7 | SOM | Jiwoong Shin | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 8 | Fuqua | Wilfred Amaldoss | HTML 본문 | 탐지 | 표제 탐지 | 미탐지 | URL 후보 |
| 9 | Stern | Anindya Ghose | HTML 본문 | 탐지 | 표제 탐지 | 표제 탐지 | URL 후보 |
| 10 | Haas | Ganesh Iyer | HTML 본문 | 탐지 | 표제 탐지 | 표제 탐지 | URL 후보 |
| 11 | HBS | Shunyuan Zhang | 공식 CV 색인 발췌 | 확인 | 확인 | 확인 | 미확인 |
| 12 | Anderson | Robert Zeithammer | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 13 | Ross | Puneet Manchanda | 공식 색인 추가 확인 | 확인 | 확인 | 확인 | 참조 확인 |
| 14 | Tepper | Tim Derdenger | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | 미탐지 |
| 15 | Johnson | Tommaso Bondi | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 16 | Simon | Kristina Brecko | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 17 | McCombs | Kathleen Li | 공식 색인 추가 확인 | 확인 | 확인 | 미확인 | 미확인 |
| 18 | Foster | Natalie Mizik | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 19 | Kenan-Flagler | Barry Bayus | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 20 | Marshall | Yanhao Wei | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 21 | Carlson | Haitao (Tony) Cui | 공식 색인 추가 확인 | 확인 | 확인 | 확인 | 참조 확인 |
| 22 | Olin | Seethu Seetharaman | HTML 본문 | 탐지 | 표제 탐지 | 표제 탐지 | URL 후보 |
| 23 | Jindal | Upender Subramanian | 공식 색인 추가 확인 | 확인 | 확인 | 확인 | 참조 확인 |
| 24 | Smith | Michel Wedel | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 미탐지 | URL 후보 |
| 25 | Daniels | Franco Berbeglia | 공식 색인 추가 확인 | 확인 | 확인 | 미확인 | 참조 확인 |
| 26 | Rady | Vincent Nijs | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 27 | Smeal | Min Ding | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 28 | Wisconsin | Ishita Chakraborty | 공식 색인 추가 확인 | 확인 | 확인 | 확인 | 참조 확인 |
| 29 | Warrington | Steven Shugan | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 30 | Fisher | Alice Li | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 31 | Mays | Yan Liu | HTML 본문 | 탐지 | 표제 탐지 | 표제 탐지 | URL 후보 |
| 32 | Gies | Unnati Narang | HTML 본문 | 탐지 | 표제 탐지 | 표제 탐지 | URL 후보 |
| 33 | Kelley | Krista Li | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 34 | Eller | Bikram Ghosh | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |
| 35 | Questrom | Garrett Johnson | HTML 본문 | 탐지 | 설명 원문 검토 필요 | 표제 탐지 | URL 후보 |

필드별 실제 탐지 근거는 `field_feasibility_35.json`, 색인 추가 검토 내용과 출처 URL은 `manual_field_validation.json`에 보존했다. 35명 전원의 필드를 수동 검증한 결과로 읽으면 안 된다. 대학 로고·사진은 공개 URL/참조 확보 가능성을 점검했으며 이미지 파일을 일괄 다운로드하지 않았다. 개인 사진 원본 검증 및 대학별 로고 최종 선정은 남아 있다.

## 상세 파일럿: Giovanni Compiani / Chicago Booth

공식 프로필과 교수 개인 사이트를 대조했다. [공식 프로필](https://www.chicagobooth.edu/faculty/directory/c/giovanni-compiani), [개인 연구 페이지](https://giovannicompiani.com/).

| 값 | 실제 확인 결과 | 저장 원칙 |
| --- | --- | --- |
| 이름·현재 직급 | Giovanni Compiani / Associate Professor of Marketing | 이름·현재 소속 표제 근거와 연구 판정 근거를 각각 저장 |
| About / Biography | 연구 설명·학력·이전 직장이 한 섹션에 존재 | 원문 섹션 보존 후 사실별 추출 |
| 학력 | Yale: PhD, MPhil, MA / Bocconi: MSc, BSc; 모두 Economics | 학위 5행, 같은 기관의 복수 학위 허용, 출처 About |
| 졸업 연도 | 점검한 HTML 두 페이지에는 없음 | NULL. CV 미파싱 상태를 함께 저장 |
| 교수 Research Interests / Keywords 표제 | 별도 표제 미확인. 연구 설명 문장은 있음 | 원문 부재 범위를 기록하고 설명 문장과 구분 |
| 교수 사진 | 공식 인물 이미지 URL 확인 | URL과 출처만 보존, 파일 복제·재사용 승인으로 해석하지 않음 |
| CV / Scholar | 링크 확인 | CV 미파싱, Scholar 미크롤링 |
| 연구물 | 개인 사이트 13항목: Working Papers 3 + Publications 10 | Publications 중 forthcoming은 accepted로 구분 |
| 논문 Keywords | 8항목에 표시 | 논문 메타데이터로 저장. 교수의 자가 선언 Keywords로 승격하지 않음 |

`pilot_compiani.json`에 실제 값과 16개 필드 관찰을 저장했고 `db/seeds/003_compiani_pilot.sql`로 DB 적재 가능성을 검증했다. 추정 졸업 연도나 연구물 날짜를 채우지 않았다. 학회 초록 수락 연도는 논문 출판 연도로 쓰지 않는다.

## API 실측 대조

두 API는 실제 공개 요청을 보내 응답을 저장했다. 현재 앱의 챗봇에 연결한 상태는 아니다.

- **OpenAlex**: 이름 검색에서 Giovanni Compiani 저자 후보와 OpenAlex ID, ORCID 후보를 받았다. 이름 검색은 후보 생성에만 사용한다. ORCID·소속·공저자·이미 확인한 논문을 대조한 뒤 저자를 확정해야 한다. API의 39 works와 개인 사이트의 13항목은 범위가 다르므로 누락/오류로 단정하지 않는다.
- **Crossref**: 개인 사이트의 `Online Search and Optimal Product Rankings: An Empirical Framework`를 제목 검색했다. 동일 제목·4명 저자의 출판본 DOI `10.1287/mksc.2022.0071`, 2024년 메타데이터를 확인했다. DOI 문자열에 든 2022를 출판 연도로 사용하지 않는다.
- 같은 검색에 나온 이전 제목의 SSRN 항목은 동일 저자이므로 버전 관계 **후보**로 저장했다. 제목이 다른 연구를 자동 합치지 않는다. 무관한 검색 결과도 있어 순위 1위나 이름 일치만으로 저자·연구물을 확정하면 안 된다.
- API는 연구물 식별자·서지 정보 보완, faculty site는 최근 working paper·연구 설명·학력·사진·현재 직급의 주 출처로 사용한다. 양쪽 출처를 덮어쓰지 않고 `matched / site_only / api_only / conflicting / uncertain` 상태로 대조한다. 이 예시는 API 전체 연구목록과 13항목 전체를 대조한 검증은 아니다.

API 응답은 `api/openalex-pilot.json`, `api/crossref-pilot.json`에 있다. Semantic Scholar는 이번 실측에서 사용하지 않았으며 선택 기능으로만 스키마에 식별자 provider를 추가했다.

## 스키마 보완과 검증

`db/migrations/001_profile_sources.sql`을 추가했다.

1. `faculty_profile_sections`: About, Research Interests, Keywords 등 원래 표제·원문·순서·스냅샷 보존.
2. `education_evidence`: About/학력 섹션/CV/API 중 어느 출처에서 어떤 학력 필드를 확인했는지 연결.
3. `faculty_keywords.origin_kind`: declared_interest / declared_keyword / research_inferred / manual 구분. 소속 교수와 원문 섹션의 소유 관계를 외래키로 검사.
4. `research_source_entries`: 사이트와 API의 서지 원문·논문 키워드·식별자를 정규화 전에 보존.
5. `research_reconciliations`: 두 출처의 매칭·불일치·버전 의심을 보존. 다른 교수의 원문 항목을 잘못 연결하면 외래키 오류.
6. `faculty_field_observations`: 찾음 / 점검 출처에서 미발견 / 접근 불가 / 링크만 발견 / 미점검 구분.
7. API JSON 스냅샷 저장 지원. AI 요약 필수 내용은 recent_research / limitations로 맞춤.

임시 로컬 PostgreSQL에서 기본 스키마, 마이그레이션, 35개교·24개 키워드 seed, 실제 파일럿 seed 및 반복 적재, 기존 smoke 검사와 추가 관계 제약 검사를 통과했다. 결과는 `schema_validation.json`에 있다. 임시 DB는 중지·삭제했고 **원격 Neon은 변경하지 않았다**. 로컬 프론트엔드는 계속 샘플 데이터를 사용한다.

## 남아 있는 전수 검증

- Booth·Kellogg·BU처럼 JavaScript 실행 후 목록이 추가되는 대학은 렌더링 결과와 수집 명단 차이를 해소해야 한다. 이번에는 Booth·Kellogg 추가 교수와 Duke·Illinois 공개 데이터 응답까지 수집했다.
- UNC·Kelley 등 페이지 나눔, Cornell HTTP 차단 및 Johnson/Dyson/Nolan 범위, USC 과거 경로의 학과 페이지 redirect를 추가 정리해야 한다.
- 정규 Assistant/Associate/Full 직급, 현재 재직 및 Quant/Hybrid 근거를 교수별로 모두 확인해야 한다. 일부 이름은 Strategy/CB와 혼합되어 검토 중이다.
- 이직·명예·별세·방문·강의교수 제외를 최종 대조해야 한다. 서로 다른 대학 사이트가 동시에 한 교수를 현직으로 표시할 수 있다.
- UTD 한 프로필 안에서도 현재 표제의 Associate와 Appointments의 Assistant 2009–Present가 충돌한다. HBS CV의 승진 정보와 예전 페이지 직급도 다르다. 수집 성공과 최신성 검증은 별개다.

이 한계 때문에 학교 `census_status`는 모두 `needs_review`로 유지했다. 확정하지 않은 데이터를 실제 검색·챗봇의 사실로 제공하지 않는다.

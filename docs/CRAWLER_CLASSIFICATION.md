# 35개교 첫 교수 페이지 — 크롤러 분류

2026-12-11. ROSTER.md 대학별 첫 교수 35명을 분석했다. 공통 수집기와 35개 학교 설정으로 구현하고, 학교별 전체 코드를 복제하지 않는다. 이번 산출물은 구조 조사·분류이며 운영 크롤러 35개가 완성된 상태는 아니다.

| 수집 유형 | 학교 수 | 구현 |
| --- | ---: | --- |
| 일반 HTML | 27 | HTTP + 공통 섹션/목록/카드 파서 + 학교별 선택자 |
| 별도 연구물 페이지 | 1 | CMU: 기본 프로필과 /publications, 페이지 넘김 |
| 공개 데이터 요청 | 2 | McCombs: DigitalMeasures GET / UT Dallas: 공개 POST |
| 브라우저 수집 | 5 | Columbia, HBS, Ross, Carlson, Wisconsin: 직접 403, 실제 브라우저 정상 |

UT Dallas는 현재 POST 500이며 브라우저에서도 #staff-list가 비어 있다. HTML 200만으로 성공으로 기록하지 않는다. McCombs 공개 응답은 200과 items 구조를 확인했다. HBS는 view별 논문/연구소개를 방문해야 한다.

| # | 대학 / 경영대학 | 첫 교수 | 유형 | 학교별 차이 |
| --- | --- | --- | --- | --- |
| 1 | University of Chicago / Booth | [Andreas Kraft](https://www.chicagobooth.edu/faculty/directory/k/andreas-kraft) | 일반 HTML | Biography 블록. 학력은 About 문장에서도 추출; 연구물은 개인 사이트/OpenAlex 보완. |
| 2 | University of Pennsylvania / Wharton | [Aviv Nevo](https://marketing.wharton.upenn.edu/profile/anevo) | 일반 HTML | WordPress 프로필의 Overview/Research 목록; 강의 섹션 제외. |
| 3 | Northwestern University / Kellogg | [Anna Tuchman](https://www.kellogg.northwestern.edu/academics-research/faculty/tuchman_anna/) | 일반 HTML | faculty-bio overview와 accordion HTML. 접힌 항목도 원문에 존재. |
| 4 | Stanford University / GSB | [Brett Gordon](https://www.gsb.stanford.edu/faculty-research/faculty/brett-r-gordon) | 일반 HTML | tab-1/tab-2와 연구 항목 HTML; Show More가 있다고 브라우저가 필요한 것은 아님. |
| 5 | Massachusetts Institute of Technology / Sloan | [Anya Shchetkina](https://mitsloan.mit.edu/faculty/directory/anya-shchetkina) | 일반 HTML | biography-chapter/publications-chapter. 본문 학력과 키워드 라벨도 확인. |
| 6 | Columbia University / Columbia Business School | [Andrey Simonov](https://business.columbia.edu/faculty/people/andrey-simonov) | 브라우저 수집 | 직접 요청 403, 브라우저 정상. 프로필 소개와 뉴스/All Activities 분리. |
| 7 | Yale University / SOM | [Alex Burnap](https://som.yale.edu/faculty-research/faculty-directory/alex-burnap) | 일반 HTML | 교육/논문/Working Papers의 섹션 및 publication teaser 반복 항목. |
| 8 | Duke University / Fuqua | [Bill Boulding](https://www.fuqua.duke.edu/faculty/william-boulding) | 일반 HTML | field--bio와 Teaching / Research Interests. 논문은 외부 소스 보완. |
| 9 | New York University / Stern | [Anindya Ghose](https://www.stern.nyu.edu/faculty/bio/anindya-ghose) | 일반 HTML | section-research-interests, section-academic-background, section-selected-publications. |
| 10 | University of California, Berkeley / Haas | [Ganesh Iyer](https://haas.berkeley.edu/faculty/iyer-ganesh) | 일반 HTML | faculty bio와 접힌 publications content가 HTML에 존재. |
| 11 | Harvard University / HBS | [Anita Elberse](https://www.hbs.edu/faculty/Pages/profile.aspx?facId=244024) | 브라우저 수집 | 직접 요청 403, 브라우저 정상. facId와 view=publications/research-summary를 별도 방문; Cases/Teaching을 논문과 구분. |
| 12 | University of California, Los Angeles / Anderson | [Anand Bodapati](https://www.anderson.ucla.edu/faculty-and-research/marketing/faculty/bodapati) | 일반 HTML | pane-tab-biography와 pane-tab-publications. DOI와 초록이 HTML에 존재하는 항목을 우선 수집. |
| 13 | University of Michigan / Ross | [Anocha Aribarg](https://michiganross.umich.edu/faculty-research/faculty/anocha-aribarg) | 브라우저 수집 | 직접 요청 403, 브라우저 정상. field-past-education 및 faculty books/publications view. |
| 14 | Carnegie Mellon University / Tepper | [Alan Montgomery](https://scholars.cmu.edu/186-alan-montgomery) | 별도 연구물 페이지 | About의 BIO/DEGREES와 /publications 경로 분리. 연구물 경로도 HTTP 200 확인; 페이지 넘김 필요. |
| 15 | Cornell University / Johnson | [Emaad Manzoor](https://business.cornell.edu/profiles/eam398/) | 일반 HTML | faculty__profile-content의 Biography/Education/Research. |
| 16 | University of Rochester / Simon | [Ali Goli](https://simon.rochester.edu/faculty/ali-goli) | 일반 HTML | Drupal field-dm-research-interests와 dm-publications가 HTML에 존재; DigitalMeasures 표기만으로 API형으로 분류하지 않음. |
| 17 | University of Texas at Austin / McCombs | [Alain Lemaire](https://www.mccombs.utexas.edu/faculty-and-research/faculty-directory/profile/?username=al52455) | 공개 데이터 요청 | 빈 HTML 셸. 공개 DigitalMeasures GET 응답 200, items 23개 확인. heading/data 구조 공통 파싱. |
| 18 | University of Washington / Foster | [Amin Sayedi](https://foster.uw.edu/faculty-research/directory/amin-sayedi) | 일반 HTML | faculty-profile 블록에 Education/Expertise/Selected Publications. 이름이 H1이 아닌 예외. |
| 19 | University of North Carolina at Chapel Hill / Kenan-Flagler | [Barry Bayus](https://www.kenan-flagler.unc.edu/faculty/directory/barry-bayus) | 일반 HTML | faculty-single-blocks에 제목 없는 소개; 학력은 소개 문장에 섞임. Areas of Expertise 분리. |
| 20 | University of Southern California / Marshall | [Anthony Dukes](https://www.marshall.usc.edu/personnel/anthony-dukes) | 일반 HTML | 프로필은 HTML. research-details-wrap/research-desc에서 저자·게재처·초록; 뉴스와 강의 제외. |
| 21 | University of Minnesota / Carlson | [Byungyeon Kim](https://carlsonschool.umn.edu/faculty/byungyeon-kim) | 브라우저 수집 | 직접 요청 403, 브라우저 정상. Education/Biography/Selected Works 구조. |
| 22 | Washington University in St. Louis / Olin | [Baojun Jiang](https://olin.washu.edu/faculty/baojun-jiang) | 일반 HTML | Education/Research Interests/Selected Publications HTML. 디렉터리 AJAX와 교수 상세 수집은 구분. |
| 23 | University of Texas at Dallas / Jindal | [B P S Murthi](https://jindal.utdallas.edu/faculty/bps-murthi/) | 공개 데이터 요청 | WordPress 셸 + staff-list.php people-detail POST. HTTP 500 및 브라우저 staff-list 비어 있음 확인. 성공으로 처리하지 말고 공식 대체 프로필/재시도 큐로. |
| 24 | University of Maryland / Smith | [Bobby Zhou](https://www.rhsmith.umd.edu/directory/bo-bobby-zhou) | 일반 HTML | profile-bio와 research abstract details; 학력은 소개 문장에 존재할 수 있음. |
| 25 | Purdue University / Daniels | [Ankit Sisodia](https://business.purdue.edu/directory/bio.php?username=asisodia) | 일반 HTML | ROSTER 링크는 학과 목록이므로 동일 교수 Ankit Sisodia의 공식 bio.php?username=asisodia로 해석해 분석. 개별 페이지 HTTP 200. |
| 26 | University of California, San Diego / Rady | [Karsten Hansen](https://rady.ucsd.edu/faculty-research/faculty/karsten-hansen.html) | 일반 HTML | profileTab의 Profile/Research Areas HTML. 학력/논문은 소개·CV 보완 가능. |
| 27 | Pennsylvania State University / Smeal | [Arvind Rangaswamy](https://smeal.psu.edu/directory/person/axr15) | 일반 HTML | Next.js이지만 본문 SSR. Expertise/Education/Selected Publications HTML; 브라우저 필수 아님. |
| 28 | University of Wisconsin–Madison / Wisconsin | [Cheng He](https://business.wisc.edu/directory/profile/cheng-he/) | 브라우저 수집 | 직접 요청 403, 브라우저 정상. faculty accordion Biography/Research; 관련 교수 카드 제외. |
| 29 | University of Florida / Warrington | [Amin Hosseininasab](https://warrington.ufl.edu/directory/amin-hosseininasab) | 일반 HTML | FacultyProfile biography/credentials 블록, education 및 유형별 publication 리스트. |
| 30 | Ohio State University / Fisher | [Alice Li](https://fisher.osu.edu/people/li.815) | 일반 HTML | Background/Education/Publications 및 faculty-profile-expertise. |
| 31 | Texas A&M University / Mays | [Alina Sorescu](https://mays.tamu.edu/directory/alina-sorescu) | 일반 HTML | WordPress details--publication 반복 카드. summary와 citation을 묶어서 수집. |
| 32 | University of Illinois Urbana-Champaign / Gies | [Nathan Yang](https://giesbusiness.illinois.edu/profile/nathan-yang) | 일반 HTML | Gies 본문에 학력·연구물 SSR. DigitalMeasures 자산이 있어도 McCombs API 어댑터가 필요한 것은 아님. |
| 33 | Indiana University Bloomington / Kelley | [Beth Fossen](https://kelley.iu.edu/faculty-research/faculty-directory/profile.html?id=BFOSSEN) | 일반 HTML | 고정 ID biography/education/selectedPublications. 학력과 관심분야 별도. |
| 34 | University of Arizona / Eller | [Bikram Ghosh](https://eller.arizona.edu/people/bikram-ghosh) | 일반 HTML | Drupal field-az-degrees와 Selected Publications; 소개는 제목 없는 본문도 확인. |
| 35 | Boston University / Questrom | [Andrey Fradkin](https://www.bu.edu/questrom/profiles/andrey-fradkin) | 일반 HTML | wp-block-amp-profile-bio와 profile data 블록. 예전 소개/최신 직급 충돌은 출처별 보관. |

## 토큰을 줄이는 구현 방식

1. HTTP·JSON·브라우저 수집, 재시도, 캐시, 해시, 원문 저장은 공통 엔진으로 구현한다. 학교별 파일은 URL 규칙·본문 범위·선택자·필드 이름·페이지 넘김만 지정한다. 35개 실행 파일이 필요하면 공통 runner를 호출하는 얇은 래퍼로 생성한다.
2. 대량 HTML을 LLM에 넣지 않는다. 코드가 본문 범위를 자르고 About, Education, Research Interest, Keyword, Publication 원문과 출처를 먼저 추출한다. 구조 변경이나 추출 실패 때만 작은 해당 구간을 검토한다.
3. 태그·사진 URL·CV 링크·논문 메타데이터 수집은 LLM 없이 처리한다. About에 포함된 학력은 별도 학력 섹션과 병합하되 문장 근거를 보관한다. 졸업연도는 명시된 경우만 기록한다.
4. Research Interest와 명시적 Keyword는 별도 필드로 보존한다. 이번 표본에서 Keyword 표제가 탐지되지 않았다고 학교 전체에 Keyword가 없다고 단정하지 않는다. 사이트의 Expertise를 임의로 명시적 Keyword로 바꾸지 않는다.
5. 교수별 OpenAlex Author ID를 검증한 뒤 논문 목록과 DOI를 보완한다. 학교 사이트에만 있는 Working Paper는 유지한다. 새 연구물/초록 또는 입력 해시가 바뀔 때만 교수별 최근 연구 AI 요약을 생성한다.
6. 매번 전체를 다시 수집하지 않고 원문 해시와 ETag/Last-Modified를 비교한다. 실패/접근 차단은 기존 값을 빈 값으로 덮어쓰지 않는다.

CMS보다 데이터가 실제로 어디에 있는지가 중요하다. Gies/Rochester의 DigitalMeasures 흔적, Smeal의 Next.js, 접힌 아코디언은 그 자체로 별도 브라우저/API가 필요하다는 뜻이 아니다.

각 학교 1명 표본이므로 운영 전 학교별 2–3명으로 선택자·빈 필드·페이지 넘김을 추가 검증한다. 교수 목록 신규 발견/페이지 넘김과 개별 교수 상세 수집은 별도 작업이다.

원문은 gzip HTML, 측정값은 observations.json, 브라우저 확인은 browser_observations.json, 공개 데이터 요청 결과는 data_endpoints/에 보관했다. 사진·PDF는 다운로드하지 않았다.

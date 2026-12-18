# 데이터 기준과 수집 파이프라인

기준: 2026-12-14. Neon 확인 수량은 대학 35개·교수 331명·영어 Bio 331명·저널 6개·저널 연구 1,631편이다. 고정된 완전성 보증이나 코드상의 영구 목표 수량은 아니다.

## 교수·사진·CV

대상은 사용자 지정 35개 경영대학의 Marketing 정규 Assistant/Associate/Full Professor 중 Consumer Behavior를 제외한 교수다. Strategy를 포함하며 별도 Quantitative Methods/Statistics/Operations 부서 전체를 자동 포함하지 않는다. 명예·방문·강의전담 등을 기본 명단에 자동 추가하지 않는다.

기존 공식/개인 페이지·CV 조사에서 이름·소속·직급·공식 프로필·개인 홈페이지·CV·사진 링크와 출처/누락 상태를 수집했다. 동명이인은 대학·기존 교수 ID로 구분한다. 링크 미확보는 실제 자료 부재를 뜻하지 않는다. 사진 로딩 실패는 이니셜로 대체한다.

로컬 통합 파일은 `data/faculty_catalog.json`, 서비스 기준은 Neon의 `directory_faculty_records`다. 로컬 증거·HTML·CV·API 원문은 대부분 Git 제외 대상이다. 저장소만 새로 clone해도 수집 원문 전체가 복구되는 구조는 아니다.

`public/`은 실제 배포 이미지다. `pic/`은 원본 보관 폴더이며 서비스 실행에 필요하지 않다. `data/university_logos.json`과 `logo_layouts.json`은 실제 이미지 경로·해시·보이는 영역을 관리한다. `scripts/measure_logo_layouts.mjs`는 현재 배포 이미지를 측정하며 원본을 변경하지 않는다. 과거 원본 재적용 스크립트를 전체 실행하면 수동 교체를 덮어쓸 수 있으므로 로고 하나를 바꿀 때는 해당 파일/메타데이터만 수정한다.

## 교수별 출판 연구

```text
현재 Neon 교수 기준선
→ OpenAlex Author ID 우선, 없으면 저장 이름으로 조회
→ 모든 결과 페이지 수신 확인
→ 게재처·출판 유형·종합 저널 텍스트 필터
→ 논문 중복 제거
→ OpenAlex 키워드 재집계
→ 검증 후 연구 관련 필드만 Neon에 병합
```

게재처 목록과 식별자는 `data/openalex_venue_policy.json`이 기준이다. 핵심 마케팅·경제·경영·정보시스템·통계·정책 관련 저널과 허용 학회, 조건부 종합 저널을 구분한다. Working paper·preprint 등은 출판 필터에서 제외한다. 기간 제한 없이 기존 교수의 출판 자료를 조회한다.

조건부 종합 저널에는 `scripts/text_research_filter.py`의 `marketing-text-v2`를 적용한다. 제목·초록에 마케팅·행동·방법론 긍정 표현이 있으면 통과한다. 초록이 있으면 명백한 무관 과학 신호를 제외하고 모호한 사례는 통과한다. **초록이 없으면 제목에 긍정 표현이 하나 이상 있어야 통과한다.** AI 판정은 호출하지 않는다.

사용자가 승인한 이름 fallback에서는 소속·동명이인을 거부 조건으로 사용하지 않는다. 따라서 게재처/내용 필터를 통과한 동명이인 논문이 섞일 수 있고, Author ID 자체에도 오연결·분리 가능성이 있다. 이름 검색에서 발견한 ID를 확인된 개인 식별자로 자동 승격하지 않는다.

DOI·Work ID와 기존 출판 중복 제거 규칙으로 연구를 묶으며 원래 식별자·연결 방식을 보존한다. API 연구 목록은 논문 전문 검증 결과가 아니다. 초록·날짜·키워드가 없으면 생성해 채우지 않는다.

## OpenAlex 키워드

1. 교수의 중복 제거된 논문을 기준으로 ID와 이름이 있는 OpenAlex 키워드를 추출한다.
2. 같은 논문의 같은 키워드 ID는 1회만 센다.
3. 교수별 등장 논문 수를 단순 합산한다. 최근 가중치·OpenAlex score·임베딩·자체 공통 주제/방법론 분류는 사용하지 않는다.
4. 횟수 내림차순, 동률이면 이름·ID 순이다. 다른 ID를 이름이 유사하다는 이유로 합치지 않는다.

구현은 `openalex_keyword_counts.py`다. 교수별 집계는 검색에 사용하고 종합 UI는 표시하지 않는다. 논문별 키워드는 기본 5개와 펼치기를 제공한다. OpenAlex 키워드가 출판사가 제공한 저자 키워드와 같다는 보장은 없다.

## 저널 전체 라이브러리

대상: Marketing Science, Journal of Marketing Research, Journal of Marketing, Quantitative Marketing and Economics, International Journal of Research in Marketing, Journal of Retailing.

```text
Crossref ISSN·발행일 기반 전체 페이지 수집
→ OpenAlex Source/DOI 보완
→ DOI 중복 제거·날짜/문서 유형 정리
→ 기존 DOI / 등록 Author ID / 이름·별칭 순서로 교수 연결
→ 완전성 검사와 Neon upsert
```

Crossref 경로는 공개 API를 사용하며 별도 키를 요구하지 않는다. OpenAlex 수집은 `OPENALEX_API_KEY`를 사용한다. 교수 연결이 없는 논문도 라이브러리에 포함한다. 날짜 정밀도와 원 온라인/인쇄 날짜를 보존하며, 연도만 있는 자료의 월은 추정하지 않는다. 편집·공지·정정 등은 `is_research=false`로 보관하고 화면 연구 목록에서 제외한다.

초기 범위는 2022-01-01부터 수집 기준일까지다. 월간 갱신은 최근 달력 3개월을 재조회한다. 3개월 밖의 모든 변경·과거 메타데이터 오류를 자동 재검사하는 작업은 아니다. API 보고 건수/실제 수신 페이지 검증이며 출판사 목차와 대조한 전수 보증은 아니다.

## 영어 Bio와 최근 연구

Bio 생성 코드는 `generate_faculty_profiles.py`, 재개 가능한 배치는 `run_bio_batch.py`다. 이름·대학·경영대학·공식/개인 링크와 `bio`, `education career` 검색어를 입력으로 직접 Gemini Google Search grounding을 사용해 영어 소개를 생성하고, 별도 호출로 한국어 번역을 저장한다. Google 검색 화면의 AI Overview를 크롤링하는 방식이 아니다.

출처와 grounding 근거를 검증해 로컬 `profile-bio.json`에 저장한다. 일부 수동 source-based 보완 Bio는 개별 생성 방식과 출처를 구분하며, 전체 Bio를 동일한 Google grounded 결과로 취급하지 않는다. Neon에는 영어/한국어와 원 payload를 저장하고 화면에는 영어만 제공한다. 학력은 확인된 Bio 서술에 포함될 수 있지만 별도 Education 섹션은 없다.

최근 연구 생성의 `--part recent` 경로는 기존 OpenAlex 논문 컨텍스트만 사용한다. **별도 최근 연구 요약을 전체 교수에게 자동 생성·갱신하는 운영 작업과 상세 UI는 현재 없다.** Copilot은 저장 논문·초록을 조회해 질문에 맞는 최근 연구를 설명할 수 있다.

Bio API 호출은 비용/쿼터가 발생할 수 있는 별도 배치다. 월간 논문 갱신이나 페이지 열람은 Bio를 재생성하지 않는다.

실행·재시도·신규 임용 처리는 [운영](OPERATIONS.md), 실제 테이블은 [DB 안내](../db/README.md)를 참고한다.

## 연구실·센터

확정 목록은 `data/research_labs.json`의 46개 조직(Quant Marketing Labs 6, Marketing Centers & Groups 13, Interdisciplinary 27)이다. 공식 연구 방향을 출처 기반으로 요약한 `research_focus_ko`와 영어 표시문 `description_en`을 저장한다. Gemini Bio 호출·추가 생성 API는 사용하지 않는다. 소개는 최근 활동이나 현재 운영 보장과 구분한다.

`sync_research_labs.py --execute`는 조직 payload와 현재 역할 관계만 전용 Neon 테이블에 적재한다. Founder / Former / Emeritus는 별도 근거로 남기고 충돌·임기 미확인·Scholar 인정만 있는 관계는 현재 카드로 연결하지 않는다. 교수 ID가 없는 인물은 새 교수로 자동 생성하지 않는다. 현재 연결은 25개 조직·고유 교수 71명·관계 82건이며, 나머지 21개 조직도 공식 사이트와 연구 방향을 표시한다.

상세 근거는 [확정 목록](RESEARCH_LABS_SURVEY.md), DB 적재는 [DB 문서](../db/README.md)를 따른다.

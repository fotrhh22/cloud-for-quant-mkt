# OpenAlex 출판 연구 수집

## 확정 범위

2026-12-11 사용자 지시: 전체 35개 대학·331개 교수 레코드를 개별 조회한다. 기간 제한 없이 확정한 게재처의 출판 연구만 반영하며 **워킹페이퍼·프리프린트는 제외**한다. Education은 프론트엔드에서 제거한다. 이전 학력 수집 파일과 DB 근거는 보관한다.

허용 목록은 `data/openalex_venue_policy.json`: 마케팅·경제·경영·정보시스템·통계·ML·사회과학·정책·종합과학 저널 45개와 CS 학회 16개. 저널은 OpenAlex Source ID를 확정했다. 학회는 해당 학회가 식별되는 게재처에 한정하며 PMLR/ACM 같은 공통 시리즈 전체를 허용하지 않는다. 목록 밖 자료를 자동 포함하는 예외는 없다.

## 수집·검증

1. 교수별 Author 검색. 이름 표기와 소속을 대조하고, 저장된 CV·공식 연구물의 DOI/제목을 저자 후보 연구물과 비교한다.
2. 근거 논문이 일치하거나 이름·기관이 일치하는 후보를 연결한다. 불확실한 후보와 교수 사이에 중복 연결된 ID는 검토 상태로 남긴다.
3. 선택된 Author ID에 대해 모든 페이지를 조회한다. 가져온 고유 Work ID 수를 API 전체 건수와 비교한다. 기간 필터와 100건 제한을 사용하지 않는다.
4. 워킹페이퍼·프리프린트·리포트·철회 연구와 허용 목록 밖 게재처를 제외한다. 논문별 소속이 다르고 CV·공저자 근거도 없는 항목은 검토 대상으로 보류한다.
5. DOI 우선 중복 제거. 동일한 정규화 제목·공저자·게재처가 모두 일치하면 같은 출판 연구로 묶는다. 원래 Work ID는 보존한다.
6. 원본 응답은 압축 캐시, 교수별 연결·제외 근거는 JSON, 화면용 출판 연구는 통합 catalog와 Neon에 반영한다.

OpenAlex 날짜는 온라인 최초 공개일 등에 해당할 수 있다. 학술지 권·호 연도와 다르더라도 추정해서 바꾸지 않는다. 초록 미제공은 null을 유지한다. 현재 소속·직급·사진은 기존 공식 자료를 유지한다. API의 주제·키워드는 프로젝트 공통 키워드로 자동 노출하지 않는다.

## 화면 조회

기본 디렉터리 API는 연구물 건수와 교수 정보만 반환한다. 교수 상세를 열면 `/api/faculty/[id]/research`에서 해당 교수의 출판 연구를 읽는다. 초록은 펼쳐서 확인한다. 상세 출처·공저자·API 주제는 정규화 연구물 테이블에 보관하고 화면용 projection에는 필요한 필드만 저장한다.

## 실행

```sh
python3 scripts/prepare_openalex_venues.py
python3 scripts/collect_openalex_research.py
python3 scripts/finalize_openalex_research.py
python3 scripts/build_faculty_catalog.py
python3 scripts/sync_openalex_research.py
```

완료된 교수 JSON과 API 응답은 재사용한다. 미해결 조회를 다시 시도할 때는 `collect_openalex_research.py --retry-unresolved`를 사용한다. API 키는 `.env`의 `OPENALEX_API_KEY`로만 관리하고 URL·로그·응답 파일에 넣지 않는다. Gemini About 생성과 공통 키워드 분류는 별도 작업이다.

공식 문서: [인증](https://help.openalex.org/api/authentication/), [페이지 조회](https://help.openalex.org/api/paging/), [연구물 필드](https://help.openalex.org/data/works/attributes/).

## 게재처 정책 v2

Science, Nature, Proceedings of the National Academy of Sciences (PNAS), Science Advances, Nature Human Behaviour를 허용 목록에서 제외했다. 기존 수집 결과에도 소급 적용하고 제외 기록은 `policy_excluded_works` 및 Neon `openalex_work_records.in_scope=false`로 보관한다.

## 게재처 정책 v3와 ID/이름 대체 수집

45개 핵심 저널과 기존 허용 학회에 공통 출판 필터를 적용한다. Science/Nature/PNAS/Science Advances/Nature Human Behaviour는 AI include 판정이 있는 논문만 포함한다. 미판정 자료는 AI 대기열에 보관하며, 사용자의 지시로 Gemini 연결·호출은 아직 하지 않는다. 분류 명세는 `data/research_ai/filter_spec.json`, 고유 논문 대기열은 `data/research_ai/pending_queue.json`이다.

저자 ID가 있으면 해당 ID의 모든 페이지를 조회한다. ID가 없으면 원문 저자 이름으로 조회한다. 이 경로에서는 소속·동명이인을 거부 조건으로 쓰지 않으며, 이름으로 찾은 논문의 다른 Author ID를 교수 식별자로 등록하지 않는다. 이름 연결은 `printed_name_fallback`으로 기록한다. 논문 DOI/제목/게재처 기준 중복 제거와 워킹페이퍼 제외는 동일하게 적용한다.

기존 보류 20명 갱신: `python3 scripts/refresh_research.py --sync`

추후 월별 전체 갱신용 명령: `python3 scripts/refresh_research.py --all --refresh --sync`

`--refresh`는 이전 API 캐시를 갱신하고 같은 실행 안에서 중복 요청을 재사용한다. 예약 실행은 아직 등록하지 않았다. Gemini를 연결한 뒤에도 논문 내용·분류 프롬프트 버전이 같은 판정은 재사용하고 신규/변경된 내용만 재분류한다.

## 2026-12-11: AI 없는 종합 저널 텍스트 필터 (정책 v4)

종합 저널 5개에는 `scripts/text_research_filter.py`의 `marketing-text-v1` 규칙을 적용한다. 동명이인·소속·CV는 사용하지 않는다. 제목·초록에 명시된 마케팅/행동/일반 방법론 신호는 통과시키고, 연결 신호 없이 명백한 생물·의학 기전·자연과학 신호가 있는 경우만 제외한다. 초록 없음·애매한 사례는 통과한다. 따라서 무관한 연구 일부가 통과할 수 있다. 핵심 저널 및 워킹페이퍼·프리프린트 제외 규칙은 유지한다.

기존 대기 93편에 대한 결과는 `data/research_text_filter/results.json`, 제목별 설명은 `REPORT.md`에 있다. 원래 대기열과 이전 교수 기록은 같은 폴더에 보존했다. AI 호출·신규 수집은 없다. `data/research_ai/pending_queue.json`, `conditional_ai_filter`, `ai_decision`은 기존 저장 구조의 이름이며 활성 판정의 method/provider/version은 텍스트 규칙임을 명시한다. 기존 LLM 프롬프트와 저자 일치 검토 초안은 비활성 참고 자료다.

향후 수집도 공통 `venue_for`에서 동일 규칙을 적용한다. 검증: `python3 scripts/test_text_research_filter.py`.

## 확정 변경: 정책 v5 / marketing-text-v2

초록이 없으면 제목에 **기존** 마케팅·행동·방법론 긍정 표현이 하나라도 있을 때만 통과한다. 없으면 제외한다. 어휘 목록과 초록이 있는 경우의 규칙은 유지한다. 기존 93편 결과는 43편 통과·50편 제외이며, 초록 부재 16편은 7편 통과·9편 제외다. 이 규칙이 위 v4의 초록 부재 무조건 통과 규칙을 대체한다.

# 현재 서비스 구조

기준: 2026-12-14, 구현 코드와 배포된 API 기준.

## 화면과 데이터 로딩

| 화면 | 경로·동작 | 데이터 |
| --- | --- | --- |
| 대학 홈 | `/`, 대학 로고 카드·대학명 검색 | 고정 35개 대학 표시 목록. DB 조회 없는 정적 페이지 |
| 교수 탐색 | 대학 내부 또는 전체 Name / Keyword | 대학 내부는 해당 대학만 조회. 전체 검색은 서버에서 이름·소속·키워드·직급 조건 적용 |
| 교수 상세 | `/faculty/{UUID}`, 목록 복귀·뒤로/앞으로 | 직접 접속은 해당 교수 기본정보만 서버 조회. 영어 Bio와 논문은 별도 병렬 요청 |
| Research | `/research`, 저널 카드 → 전체/개별 저널 | 정적 화면 → 저널 메타데이터 → 논문 20편 단위 조회 |
| Labs & Centers | `/labs`, 대학·범주·텍스트 검색 | 정적 화면 → `/api/labs` 간결한 조직 정보 → 현재 연결 교수 기본 카드만 40명씩 조회 |
| Research Copilot | `/agent`, 독립 채팅 탭 | 정적 화면. 대화 시 모델이 전체 DB의 검색 도구 선택 |

교수 상세의 연구 상자는 높이를 제한하고 내부 스크롤을 사용한다. 최초 20편 이후 `Load more research`로 추가한다. 원문·초록·논문별 키워드를 제공하며 교수별 종합 키워드는 표시하지 않는다.

검색·필터·스크롤 위치는 화면 전환/새로고침 시 초기화하는 기존 동작을 유지한다. 같은 탭에서 탭을 오갈 때 채팅 대화는 유지하고 새로고침하면 초기화한다. 데이터 캐시는 선택 상태 저장과 독립적이다.

## 구성

- UI: `src/components/explorer.tsx`, `research-browser.tsx`, `research-keyword-filter.tsx`, `agent-connection.tsx`, `chat-markdown.tsx`.
- 교수 조회: `catalog.ts`, `use-faculty-directory.ts`, `directory-wire.ts`. 대학 내부 응답의 중복 키워드 ID·이름은 사전으로 묶어 전달하고 정확히 복원한다.
- 저널 조회: `research.ts`, `research-query.ts`, `research-types.ts`.
- 공통 캐시: `client-data-cache.ts`, `public-cache.ts`.
- AI: `chat-agent.ts`, `chat-tools.ts`, `chat-context.ts`와 `/api/chat`.
- 데이터: Neon PostgreSQL, `@neondatabase/serverless`의 HTTP 조회. 정기 수집은 별도 Python/GitHub Actions 작업이다.
- 배포: Next.js → OpenNext 빌드 → Cloudflare Worker. 정적 파일은 `ASSETS`로 제공한다.

파일 경로는 `src/lib/` 기준이다. Research UI·Markdown 렌더러는 필요한 시점에 불러오는 별도 JavaScript 묶음이다.

## 공개 조회 API

| API | 반환·조건 |
| --- | --- |
| `GET /api/directory` | 전체 검색 결과의 간결한 교수 정보. `q`, 반복 `keyword`, `rank`, `school` 필터 |
| `GET /api/directory?university=u1` | 대학 내부 교수·검색용 키워드. `ids`와 동시 사용 불가 |
| `GET /api/directory?ids=UUID,...` | 연결 카드에 필요한 교수만 조회, 최대 40명 |
| `GET /api/directory/keywords?q=...` | 전체 교수 검색의 키워드 후보, 이름순 최대 100개·전체 일치 수 |
| `GET /api/faculty/{id}/profile` | 저장 영어 Bio·전체 연구 건수. 논문 목록은 별도 API |
| `GET /api/faculty/{id}/research?offset=0` | 논문 최대 20편·전체 건수·다음 offset |
| `GET /api/research/options` | 6개 저널·연월·수집 건수 |
| `GET /api/research` | 연도·월·저널·검색어·키워드·페이지 조건의 논문 20편 |
| `GET /api/research/keywords` | 현재 저널·기간·검색어 범위의 빈도순 키워드 최대 100개. `keywordQuery`로 전체 후보 검색 |
| `GET /api/labs` | 활성화된 46개 조직의 영어 소개·대학·범주·공식 사이트·현재 교수 ID/역할. 과거·보류 관계는 공개 연결에서 제외 |
| `GET /api/health` | 설정·테이블·조회 가능 여부를 분류한 상태 응답 |

같은 필터 내 여러 선택은 OR, 필터 종류 간에는 AND다. Research 키워드 후보 집계에는 선택 키워드 자체를 적용하지 않아 다른 OR 후보를 계속 선택할 수 있다. 교수 검색의 여러 검색 단어는 AND로 결합한다.

## 캐시와 실패

공개 데이터만 브라우저 HTTP 60초, 탭 메모리 5분, Worker 메모리/Cloudflare Cache API 5~10분 캐시한다. 같은 요청은 합치고 실패 응답은 캐시하지 않는다. Cache API는 위치별 캐시이며 새 KV/R2 바인딩은 사용하지 않는다.

캐시 크기를 제한하며, 사진/CV 원본이나 비밀 키를 이 캐시에 넣지 않는다. 새 Neon 조회 경로에는 12초 제한이 있다. 실패한 섹션의 재시도 버튼을 제공한다. AI 요청은 별도의 제한과 오류 처리를 사용한다.

교수 이름·소속이 이미 있으면 상세 기본정보를 즉시 표시하고, Bio·논문의 로딩 상태를 분리한다. 같은 탭에서 아직 유효한 자료를 다시 열면 HTTP 요청을 생략한다. 캐시가 없는 첫 요청에는 DB·네트워크 지연이 남는다.

대학 표시 범위는 `src/lib/universities.ts`, 로고는 `data/university_logos.json`·`logo_layouts.json`과 `public/university-logos/`를 사용한다. 신규 교수는 Neon에 등록되면 조회 대상이지만 대학 자체를 추가할 때는 고정 표시 목록도 변경해야 한다.

성능 측정·검증 범위는 [성능 보고서](PERFORMANCE_REFACTOR.md), 배포·갱신은 [운영](OPERATIONS.md)을 따른다.

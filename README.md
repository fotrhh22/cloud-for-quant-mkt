# Quant Marketing Cloud

35개 대학의 Quant Marketing 교수와 연구를 탐색하고, 관심사에 맞는 교수·논문을 추천받는 서비스다. Next.js·Neon·Cloudflare Workers/OpenNext를 사용한다.

- 서비스: https://quant-marketing-cloud.fotrhh22.workers.dev/
- 저장소: https://github.com/fotrhh22/cloud-for-quant-mkt
- 2026-12-14 Neon 확인: 대학 **35개**, 교수 **331명**, 영어 Bio **331명**, Research 저널 **6개**, 저널 연구 **1,631편**. 운영 데이터 갱신에 따라 수량은 달라질 수 있다.

[Research Copilot 전체 아키텍처·단계별 계획·Neon 검증 결과](docs/COPILOT_ARCHITECTURE.md)

## 현재 기능

| 탭 | 제공 기능 |
| --- | --- |
| Faculty | 대학별 탐색, 전체 이름·OpenAlex 키워드 검색, 대학·직급 필터, 교수 상세 페이지 |
| Research | 6개 마케팅 저널의 2022년부터 현재까지 논문, 연도·월·키워드·검색 필터, 논문에서 등록 교수로 연결 |
| Research Copilot | 전체 교수·저장 연구물을 모델의 읽기 전용 도구로 검색하고 근거 논문과 함께 답변 |

교수 상세에는 사진·소속·직급·공식 프로필·개인 홈페이지·CV 링크, 영어 About, 출판 연구·초록·논문별 키워드를 표시한다. Bio와 논문은 독립적으로 로딩하며 연구는 20편씩 추가 조회한다.

키워드는 OpenAlex keyword ID를 그대로 사용한다. 같은 논문에서는 1회씩 세고 교수별 등장 논문 수를 단순 합산한다. 교수별 키워드 종합·별도 Education UI·임베딩/공통 Topic·Method 분류는 현재 기능에 포함하지 않는다. 이름만으로 논문을 연결하는 fallback이 있어 동명이인 오류 가능성은 남아 있다.

## 로컬 실행

```sh
npm ci
cp .env.example .env.local
# .env.local에 실제 환경변수를 설정한 뒤 실행
npm run dev
```

기존 `.env.local`이 있으면 복사하지 않고 필요한 값만 갱신한다.

| 환경변수 | 용도 |
| --- | --- |
| `DATABASE_URL` | 서버의 Neon pooled 연결 |
| `DATABASE_URL_DIRECT` | 선택: 수집·SQL 적재 시 direct 연결 우선 사용 |
| `GEMINI_API_KEY` | 기본 Gemini 채팅 및 별도 Bio 생성 배치 |
| `GEMINI_CHAT_MODEL` | 선택: 기본 채팅 모델. 현재 코드 기본값 `gemini-3.1-flash-lite` |
| `COPILOT_AGENT_MODE`, `GEMINI_ANSWER_MODEL` | 기본 `split`. 사이트 답변 모델은 기본 검색 모델과 동일하며 별도 지정 가능. 기존 방식은 `integrated` |
| `COPILOT_SEARCH_INDEX`, `COPILOT_SEARCH_MODE` | 기본 `1`, `coverage`. 010 마이그레이션과 검색 데이터 갱신 필요. 미구축 DB는 인덱스 플래그를 0으로 설정 |
| `CF_ACCOUNT_ID`, `CF_AI_GATEWAY_ID`, `CF_AIG_TOKEN` | 기본 및 개인 키 채팅 공통 [Cloudflare AI Gateway 설정](docs/RESEARCH_COPILOT.md#cloudflare-ai-gateway). 토큰은 Worker Secret에 저장 |
| `OPENALEX_API_KEY` | 수집 작업용. 사이트 조회만 할 때는 불필요 |

사용자 Gemini·OpenAI·Claude 키는 사이트 연결 설정에서 입력하며 서버 환경변수에 등록하지 않는다. 개인 키는 탭 메모리에 유지하며 채팅 생성은 설정된 Gateway를 경유하고 모델 목록은 서버가 공급자에 직접 조회한다. 실제 비밀 값은 Git에 넣거나 `NEXT_PUBLIC_*`로 노출하지 않는다.

## 검증과 배포

```sh
npm run typecheck
node scripts/test_public_data.mjs
node scripts/test_public_data.mjs --live-db  # 실제 Neon 읽기 전용 검증
node scripts/test_chat.mjs                 # 제공업체 mock 포함, 유료 모델 호출 없음
npm run cf:build
npm run cf:check                          # 업로드 없는 배포 사전 검증
```

`npm run test:e2e`는 설치된 Chrome과 로컬 데이터가 필요한 별도 브라우저 검사다. 위 HTTP·단위 검증과 구분한다.

현재 배포는 GitHub의 Cloudflare 연동을 사용한다. `npm run cf:deploy`는 빌드 후 실제 배포하는 별도 명령이다. 설정·Secret·월간 수집 실행법은 운영 문서를 따른다.

## 문서

- [현재 구조와 화면·API](docs/ARCHITECTURE.md)
- [데이터 기준·수집·키워드·Bio](docs/DATA_PIPELINES.md)
- [환경변수·배포·월간 갱신·신규 교수 운영](docs/OPERATIONS.md)
- [Research Copilot 도구·모델·답변 표시](docs/RESEARCH_COPILOT.md)
- [성능 개선과 실제 측정값](docs/PERFORMANCE_REFACTOR.md)
- [35개 대학 공식 목록 출처](docs/FACULTY_DIRECTORIES.md)
- [연구실·센터 확정 목록](docs/RESEARCH_LABS_SURVEY.md) — 46개 조직(6 / 13 / 27), 현재 교수 ID 71개·연결 82건. 역할·출처 포함, 아직 서비스 미반영
- [Neon 테이블과 초기 구축](db/README.md)

README는 현재 구현의 진입점이다. 과거 단계별 계획·파일럿 평가 문서는 중복을 제거하고 위 문서로 통합했다.

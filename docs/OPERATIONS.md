# 실행·배포·정기 갱신

기준: 2026-12-14. 코드는 GitHub `fotrhh22/cloud-for-quant-mkt`의 `main`에 반영되어 있고 Cloudflare GitHub 연동으로 배포한다. 예약 작업의 Secret 등록·최근 실행 성공 여부는 GitHub Actions에서 별도로 확인한다.

## 환경 구분

| 위치 | 설정 |
| --- | --- |
| 로컬 `.env.local` | `DATABASE_URL`, 선택 `DATABASE_URL_DIRECT`, 필요 시 `OPENALEX_API_KEY`, `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL` |
| Cloudflare 런타임 Secret | `DATABASE_URL`, 기본 Gemini 사용 시 `GEMINI_API_KEY`, Gateway 사용 시 `CF_AIG_TOKEN` |
| Cloudflare 일반 변수 | 선택 `GEMINI_CHAT_MODEL`, Gateway 사용 시 `CF_ACCOUNT_ID`, `CF_AI_GATEWAY_ID` |
| GitHub Actions Secrets | `OPENALEX_API_KEY`, `DATABASE_URL_DIRECT` 또는 `DATABASE_URL` |

웹사이트에는 OpenAlex 수집 키가 필요 없다. 사용자 개인 Gemini·OpenAI·Claude 키는 연결 설정에서 받고 현재 탭 메모리에서만 유지한다. `.env*`, `.dev.vars`, 수집 원문은 Git 제외 대상이며 실제 값은 로그·README·명령 인수에 넣지 않는다.

## Cloudflare Workers / OpenNext

Worker 이름은 `quant-marketing-cloud`, 공개 주소는 `https://quant-marketing-cloud.fotrhh22.workers.dev/`다. 별도 도메인을 구매하지 않아도 된다. 현재 배포 대상은 Pages 정적 호스팅이 아니라 서버/API를 포함하는 Worker다.

`wrangler.jsonc`의 현재 바인딩:

| 이름 | 역할 |
| --- | --- |
| `ASSETS` | OpenNext 정적 파일 |
| `WORKER_SELF_REFERENCE` | 같은 Worker를 가리키는 OpenNext 내부 서비스 호출 |
| `AI_RATE_LIMITER` | AI 요청의 IP 기반 분당 6회 제한. namespace ID `32411` |

`DATABASE_URL`·`GEMINI_API_KEY`는 이 바인딩과 별개인 Secret이다. 현재 placement는 `gcp:us-east4`로, Gemini 호출의 지원 지역 문제를 피하도록 유지한다. DB 경로만 보고 전체 Worker 위치를 변경하지 않는다.

```sh
npm run cf:build    # Next.js + OpenNext, 번들에서 로컬 env 값 제거
npm run cf:check    # 업로드 없는 dry-run
npm run cf:preview # 빌드된 Worker의 로컬 실행
```

로컬 preview 준비는 `.env.local`의 DB 연결로 `.dev.vars`를 만들 수 있으며 기존 파일을 덮어쓰지 않는다. 연결을 바꾸면 `.dev.vars`도 확인한다. 정적 화면과 공개 API 캐시에는 별도 R2/KV 바인딩이 필요 없다.

GitHub 자동 배포와 별도로 CLI에서 실제 배포할 때:

```sh
npx wrangler login
npx wrangler secret put DATABASE_URL
npx wrangler secret put GEMINI_API_KEY
npm run cf:deploy
```

Secret 값은 대화형 입력창에 넣는다. CLI 배포는 실제 서비스 변경이다. 현재 프로젝트의 CLI는 Wrangler이며 이 문서 정리에서 도구 교체나 플랜 변경은 하지 않았다.

배포 후 `/api/health`와 공개 조회 API를 확인한다. `X-Data-Cache`의 `miss`/`memory`/`edge`, `Server-Timing`으로 데이터 처리 시간을 구분한다. 캐시 정책·측정 한계는 [성능 보고서](PERFORMANCE_REFACTOR.md)를 따른다. 코드 빌드 통과가 Workers CPU 한도나 외부 API 무료 사용을 보장하지는 않는다.

### Research Copilot 실패 로그

`wrangler.jsonc`에 `observability.enabled: true`를 설정했다. 이 설정을 포함한 새 Worker가 배포된 뒤 Cloudflare **Workers & Pages → quant-marketing-cloud → Observability**에서 `chat_diagnostic` 또는 화면 오류의 reference ID를 검색한다. 저장 로그는 수집 지연이 있을 수 있다. [Cloudflare 공식 Workers Logs 안내](https://developers.cloudflare.com/workers/observability/logs/workers-logs/).

먼저 `event: request_failed`의 `category`, `code`, `stage`, `elapsed_ms`, `stage_ms`를 확인한다. 요약의 `attempts`에서 모델 전환과 HTTP 상태, `searches`에서 도구별 검색 결과를 확인한다. 같은 요청 ID의 `sdk_failure`와 `model_retry`를 대조해 예외와 복구 경로를 추적한다. 구체적인 필드와 오류 코드는 [Copilot 진단 문서](RESEARCH_COPILOT.md#실패-진단과-시간-로그)를 따른다.

## 월간 GitHub Actions

| 작업 | 파일 | 일정: Asia/Seoul | 범위 |
| --- | --- | --- | --- |
| 통합 실행 | `.github/workflows/monthly-copilot.yml` | 매월 1일 09:17 | 각 단계 성공 후 다음 단계 실행 |
| 교수 OpenAlex | `monthly-openalex.yml` | 1단계 | 교수별 출판 연구·키워드 |
| 저널 | `monthly-journals.yml` | 2단계 | 최근 달력 3개월 Crossref → OpenAlex → 교수 연결 |
| SSRN | `monthly-ssrn.yml` | 3단계 | 6개 주제와 교수 논문, 버전·출판본 매칭, 최초 게시 연도 |
| Copilot | 통합 실행의 copilot 작업 | 4단계 | 활성 대표본, 검색 인덱스, 변경분 BGE-M3, 검증 |

예약은 UTC `17 0 1 * *` 한 곳에서 관리한다. 원본별 수동 실행은 해당 원본만 갱신한다. 기존 Neon 기준으로 검색과 임베딩만 재개할 때는 Monthly Research Copilot refresh에서 `index_only`를 선택한다. 원본 하나가 실패하면 이전 단계의 원본 변경은 유지되고 검색 갱신은 건너뛴다. 임베딩 실패 시 검색 테이블과 저장된 벡터는 유지된다.

Actions에 기존 `OPENALEX_API_KEY`, `DATABASE_URL_DIRECT` 또는 `DATABASE_URL`과 함께 `CF_ACCOUNT_ID`(Variable 또는 Secret), Workers AI 실행 권한의 `CLOUDFLARE_API_TOKEN`(Secret)이 필요하다. Worker의 Gateway 토큰을 자동으로 읽지 않는다.

검색 인덱스는 원본에서 빠진 교수 논문과 연결을 파생 테이블에서만 정리한다. 기존 교수 원본 키 또는 SSRN 제외 교수 연결의 1% 초과 누락, 저널 원본 키나 교수 자체의 누락은 자동 반영하지 않고 롤백한다.

교수 갱신은 Neon 기준선을 가져와 수집 후 연구 관련 JSON 필드만 병합한다. 교수 집합 변경, 기존 논문의 0건 전환·급감, 전체 연결의 20% 이상 감소는 import 전에 중단한다. 정당한 감소는 보고서를 검토한 뒤 수동 실행의 `allow_large_drop`을 사용한다.

저널 갱신은 완전한 페이지 수신을 확인하고 트랜잭션·DB advisory lock 안에서 upsert한다. 최근 범위 밖 논문을 삭제하지 않고, 이번 응답에 없는 기존 초록·키워드·권호·연결을 보존한다. 전체 과거 기간을 매월 다시 조회하는 작업은 아니다.

수집 코드는 준비·배포되어 있지만 Secret 값이나 과거 Actions 성공 여부를 이 문서 작성만으로 추정하지 않는다. 기본 브랜치의 Actions 화면에서 확인한다.

## 터미널에서 연구 갱신

교수 전체 갱신은 **외부 API 호출 및 Neon 쓰기**를 수행한다. `--bootstrap-neon`은 로컬 카탈로그를 Neon 기준선으로 재작성한다.

```sh
python3 scripts/refresh_research.py --all --refresh --sync --bootstrap-neon
```

`--sync`를 빼면 Neon import는 생략하지만 수집 API 호출과 로컬 파일 변경은 진행한다. 이 스크립트에는 별도 `--execute` dry-run 게이트가 없다.

저널은 계획 확인/수집/적재를 구분한다.

```sh
python3 scripts/refresh_marketing_journals.py                 # 계획만, API/DB 호출 없음
python3 scripts/refresh_marketing_journals.py --execute       # 실제 수집·staging
python3 scripts/refresh_marketing_journals.py --execute --sync # 수집 후 Neon 반영
```

기록은 `data/refresh_runs/last-run.json`, `data/journal_refresh/last-run.json`이다. 실패한 lock 파일은 다른 작업이 실행 중인지 확인한 뒤 처리한다. 원문·키·전체 환경변수를 artifact로 업로드하지 않는다.

2022년부터 전체 저널을 다시 수집하고 SQL만 생성할 때:

```sh
python3 scripts/collect_marketing_journals.py --start 2022-01-01 --execute
python3 scripts/export_marketing_journal_sql.py
```

수집 종료일 기본값은 실행일이다. SQL 생성은 DB 쓰기가 아니며 적용은 [DB 안내](../db/README.md)를 따른다.

## Bio 생성·저장

현재 영어 Bio 331개가 Neon에 있다. 생성 명령은 필요한 재생성/신규 인물 작업에만 사용한다.

```sh
# 계획 확인: API 호출 없음
python3 scripts/generate_faculty_profiles.py --name 'Anita Elberse' --part bio
# 실제 Gemini 영어 생성 + 한국어 번역 호출
python3 scripts/generate_faculty_profiles.py --name 'Anita Elberse' --part bio --execute
# 전체 미완료 Bio 재개: --execute 없이도 실제 API를 호출하는 배치
python3 -u scripts/run_bio_batch.py --workers 1
```

동명이인은 `--faculty-id UUID`로 지정한다. 완료된 로컬 결과/단계 캐시를 재사용하며 `--refresh`는 재생성을 유발한다. 배치는 503을 별도 분류해 간격을 두고 재시도한다. 429는 이 배치에서 일반 실패로 기록하므로 할당량을 확인한 뒤 재실행한다. 원문 오류/키는 출력하지 않는다.

생성 결과는 `data/faculty_profiles/{UUID}/profile-bio.json`에 저장하고 자동으로 Neon에 반영하지 않는다. 동기화는 검증과 쓰기를 구분한다.

```sh
python3 scripts/sync_faculty_biographies.py --expected 331
python3 scripts/sync_faculty_biographies.py --expected 331 --execute
```

`--expected`는 로컬 완료 결과 개수에 맞춰 명시한다. 331은 이번 확인 시점의 전체 교수 수이며 신규 명단에 영구 적용할 숫자가 아니다. 화면은 저장 영어 원문을 표시한다. 월간 연구 수집은 Bio 생성·번역을 자동 실행하지 않는다.

## 신규 임용·이동

현재 월간 작업은 **Neon에 이미 등록된 교수**를 갱신한다. 공식 대학 명단의 신규 인물을 자동 발견·추가하는 기능은 아직 없다.

1. 공식 명단/개별 프로필에서 현재 소속·직급·대상 Marketing 범위를 확인한다.
2. 기존 교수인지 확인하고 이동 인물은 기존 `faculty_id`를 유지한다. 대학+이름으로 ID를 단순 재생성하지 않는다.
3. 등록·소속·사진/CV/공식 링크·누락 상태를 갱신한 뒤 연구를 수집하고 Bio를 별도 생성한다.
4. 목록에서 사라졌다는 이유만으로 교수·기존 연구를 삭제하지 않는다.

과거 `sync_faculty_catalog.py` 전체 import에는 35개 대학·331명 검사와 전체 projection 덮어쓰기가 있다. 신규 명단을 무심코 이 명령으로 넣거나 오래된 로컬 snapshot을 운영 DB에 적재하지 않는다. 명단 변경 시 import 검사와 인물 식별 처리를 함께 검토해야 한다. 월간 연구 갱신도 실행 중 명단 변경을 감지하면 중단한다.

## 로컬 원문과 복구

코드·스키마·정적 자산·workflow는 Git에 있고, CV·수집 원문·Bio 생성 캐시는 주로 Git 제외 로컬 파일이다. Git clone을 원문 백업으로 취급하지 않는다. Neon 데이터 및 필요한 로컬 수집 폴더는 별도로 백업한다. 공개 API의 캐시 데이터와 교수별 UI 정보는 원문/검증 이력의 대체가 아니다.

# Research Copilot

Faculty / Research / Research Copilot 중 Copilot은 전체 등록 대학·교수와 저장 연구물을 대상으로 한다. 현재 보고 있는 대학이나 교수로 범위를 자동 고정하지 않는다. 배포 실행 환경은 Cloudflare Workers/OpenNext이며, 그 안에서 모델 호출을 관리하는 라이브러리는 Vercel AI SDK와 Gemini·Claude·OpenAI 어댑터다. Vercel 호스팅이나 Vercel AI Gateway를 사용한다는 뜻은 아니다.

## 실행 흐름

```text
사용자 질문과 완료된 대화
→ Search Agent가 읽기 도구와 조건 선택
→ 서버 검증 후 Neon 조회. 주제 검색은 전문 검색과 BGE-M3를 Coverage로 결합
→ 근거 확인 후 필요하면 한 번 더 조회
→ Answer Agent가 도구 없이 선별된 근거와 대화로 Markdown 답변 스트리밍
→ 서버가 실제 도구 결과에 있는 논문·교수 링크만 연결
```

기본 `COPILOT_AGENT_MODE=split`에서는 검색 중 출력된 문장을 사용자에게 보내지 않는다. 요청한 자료 유형에 유효한 결과가 없거나 교수만 찾고 논문이 더 필요하면 두 번째 조회 기회를 준다. 주제 적합도 자체를 검사하는 단계는 없다. 사이트 기본 모델은 두 역할 모두 Gemini 3.1 Flash-Lite다. `GEMINI_ANSWER_MODEL`은 사이트 답변에만 적용된다. 개인 키는 두 단계 모두 사용자가 선택한 모델을 쓴다. 이전 통합형은 `COPILOT_AGENT_MODE=integrated`로 선택한다.

## 모델이 사용할 수 있는 도구

| 도구 | 입력 | 반환 / 사용 목적 |
|---|---|---|
| `search_research` | 자유 영문 검색어 배열, 교수 ID 필터, 날짜 범위, 저널, 페이지 | 교수 연구물, 6개 저널, SSRN 검색. SSRN만 조회할 때 journal=SSRN. 논문·짧은 초록·키워드·연결 교수·안정적인 P-reference 반환 |
| `search_faculty` | 이름·소속·Bio 검색어 배열, 대학, 페이지 | 교수 신원과 배경 탐색. 논문 본문 검색은 아니므로 연구 관심사 추천에는 논문 검색도 사용 |
| `get_research` | 이 턴의 P-reference, 논문 ID, DOI 또는 OpenAlex ID | 더 긴 저장 초록·서지정보·연결 교수 확인. 논문 전문은 제공하지 않음 |
| `get_faculty` | 확인된 교수 ID | 저장된 Bio와 소속·직급. 연구물은 교수 ID로 논문 검색 |
| `get_directory_stats` | 없음 | 대학·교수·저널 연구물·SSRN 대표본 별도 집계. 제한된 검색 결과를 전체 수치로 오인하지 않도록 제공 |

도구 설명은 `src/lib/chat-tools.ts`의 `toolDescriptions`에 있다. 각 도구의 검색 범위, 쿼리 매칭 방식, 재검색 권장 방법, 자료 한계가 모델에 전달된다. 연구 검색은 한 문구 내 단어를 AND로, 여러 문구를 OR로 매칭한다. 전체 키워드를 하나의 긴 문구에 넣는 대신 모델이 대안 검색어와 필터를 자유롭게 정한다.

## 경계와 자료량

- 모델 단계는 최대 3회다. 검색 1~2단계와 답변 1단계로 구성한다. 전송 실패에 따른 모델 전환은 별도다.
- 읽기 도구 실행 요청 최대 5회, 동시 실행 최대 3개. 같은 요청은 해당 대화 턴에서 캐시한다.
- 검색 페이지당 최대 12건. 모델은 `has_more`와 `next_offset`을 보고 추가 페이지 여부를 선택한다.
- 검색 초록은 최대 500자, 상세 초록은 최대 10,000자. 짧은 결과만으로 방법·결과를 추정하지 말고 필요한 상세를 읽도록 안내한다.
- 도구 결과 누적 크기 80,000자에 도달하면 추가 조회를 멈추고 확보한 근거로 답한다.
- 전체 요청 180초, 기본 Gemini는 시도당 첫 응답 바이트까지 20초, 개인 키는 HTTP 응답 헤더까지 65초, 재시도를 포함한 논리 단계당 최대 145초, 응답 스트림 시작 후 첫 의미 있는 출력 60초, 출력 간격 25초, 도구당 15초 제한. 전체 제한이 우선한다.
- 요청에 ‘최근 N년’ 또는 ‘past/last N years’가 있으면 해당 기간 안에서 조회하도록 날짜 경계를 유지한다. 그 외 구체적인 날짜 조건은 모델이 도구 인자로 지정한다.
- 날짜가 연도만 있는 자료는 필터 계산에서 1월 1일로 취급하며, 도구 반환에 이 한계를 명시한다.

## 답변과 근거

최종 답변은 자연스러운 Markdown이다. 답변 전체를 JSON으로 생성하게 하지 않는다. SDK가 제공업체별 표준 함수 호출과 도구 결과 전달을 처리하므로 Gemini의 thought signature, Claude의 tool_use/tool_result ID, OpenAI Responses의 호출 연결을 보존한다.

P-reference는 서버의 턴별 근거 저장소가 부여한다. 재검색과 상세 조회에서도 같은 논문은 같은 reference를 사용한다. 교수 카드와 DOI 링크는 모델이 만든 URL이 아니라 실제 조회된 자료에서 조립한다. 서버는 복합 인용을 분리하고 미등록 번호를 삭제한다. 검색 후보에서 전체 제목이 유일하게 일치하면 인용을 복구한다. 최종 텍스트와 링크 카드는 같은 목록에서 만든다. 주장의 사실 여부는 별도로 검증하지 않는다.

기본 인덱스에서 SSRN은 게시 연도와 출판 정보를 분리한다. 게시 연도가 없는 경우 OpenAlex 연도를 사용한다. 출판 정보가 없으면 출판 여부 미확인으로 취급한다. 이전 검색 경로(COPILOT_SEARCH_INDEX=0)는 교수 및 저널 논문만 제공한다.

초록은 전문이 아니며, 교수 연결이 없다는 것은 미연결 상태다. 검색된 후보가 없다고 전체 DB에 교수가 없다고 결론내리지 않도록 안내한다. 실패하거나 미완료된 답변은 다음 모델 대화에서 제외한다. 이전 답변의 논문 제목·ID는 후속 질문의 재조회 단서로 유지한다.

## 제공업체와 키

운영 환경에서는 기본 Gemini와 개인 Gemini·OpenAI·Claude 채팅 모두 같은 Cloudflare AI Gateway를 사용한다. 개인 키는 요청마다 공급자 인증 헤더로 전달하며 Gateway 저장 키로 등록하지 않는다. 기본 Gemini는 서버 Secret을 사용하고, 사용자 키는 현재 탭 메모리에만 유지한다. 모델 목록 조회 및 모델군을 실제 모델 ID로 변환하는 과정에서는 Worker가 공급자에 직접 연결한다. 키·요청 본문·원문 오류는 로그에 출력하지 않는다. OpenAI 응답 저장은 비활성화한다.

## Cloudflare AI Gateway

기본 채팅만 `gemini-3.1-flash-lite` → `gemini-3.5-flash-lite` → `gemini-3.8-flash` 순으로 시도한다. `GEMINI_CHAT_MODEL`이 설정돼 있으면 해당 모델을 먼저 사용하고 중복을 제외해 최대 3개까지 시도한다. 기존 3.8 설정은 삭제하거나 3.1 Flash-Lite로 변경한다.

1. Cloudflare AI Gateway에서 `quant-marketing-copilot`을 만들고 Settings에서 Authenticated Gateway를 확인한다. [Create token for this gateway](https://developers.cloudflare.com/ai-gateway/configuration/authentication/)로 해당 Gateway의 실행 권한만 부여한다.
2. Workers & Pages → quant-marketing-cloud → Settings → Variables and Secrets에서 Production 런타임에 아래 세 값을 함께 배포한다. 기존 `GEMINI_API_KEY`와 `DATABASE_URL`은 유지한다.

| 이름 | 유형 | 값 |
|---|---|---|
| `CF_ACCOUNT_ID` | Text | Gateway를 소유한 Cloudflare 계정의 32자리 ID |
| `CF_AI_GATEWAY_ID` | Text | 생성한 Gateway ID (예: `quant-marketing-copilot`) |
| `CF_AIG_TOKEN` | Secret | 발급한 실행 토큰 원문. Bearer 접두사는 코드가 붙인다. |

3. [Google AI Studio 전용 경로](https://developers.cloudflare.com/ai-gateway/usage/providers/google-ai-studio/)로 기존 Gemini 키를 전달한다. Gateway에 Google 키를 다시 등록할 필요가 없다. 캐시와 추가 재시도는 끈다. 로그를 사용할 경우 [본문 저장](https://developers.cloudflare.com/ai-gateway/observability/logging/)을 끈다. 코드도 `cf-aig-collect-log-payload: false`를 전송한다.
4. 기본 채팅으로 질문한 후 Worker 요약 로그에서 `gateway: true`와 `attempts`의 모델 순서를 확인하고 Gateway 요청 기록과 대조한다. 로컬에서 세 변수를 모두 생략하면 공급자에 직접 연결한다. 일부만 설정하면 구성 오류를 반환한다.

개인 Gemini는 `google-ai-studio/v1beta/models/…:streamGenerateContent`, Claude는 `anthropic/v1/messages`, OpenAI는 `openai/responses`로 호출한다. 개인 키는 선택 모델을 유지한다. Gateway에서 실패해도 직접 연결로 우회하지 않는다. Gateway의 추가 재시도와 캐시는 끄고 Logpush 사용 시 본문·인증 헤더가 내보내지지 않도록 별도 확인한다.

기본 Gemini 모델 전환은 Worker가 담당하므로 직접 연결에서도 작동한다. HTTP 429·502·503·504, 응답 시작 전 시간 초과나 연결 실패 시 같은 요청을 다음 모델에 보낸다. 이미 실행한 DB 조회는 반복하지 않는다. 성공한 모델을 해당 질문의 후속 단계에 유지하며 다음 질문은 기본 모델부터 시작한다. 인증·입력 오류, 사용자 취소, 이미 시작한 답변 스트림은 자동 전환하지 않는다. 실패한 마지막 질문은 Retry로 다시 보낼 수 있다.

## 실패 진단과 시간 로그

각 채팅 요청은 서버가 생성한 `request_id`로 연결한다. 응답의 `X-Chat-Request-ID`, SSE 오류 객체의 `requestId`, 서버의 `chat_diagnostic` 로그가 같은 ID를 사용한다. 화면 오류에는 실패 단계·전체 경과 초·ID 앞 8자리(reference)를 표시한다. 질문 내용·검색어·도구 인자·API 키·DB 연결 문자열·원문 오류 본문은 로그에 넣지 않는다.

| 기록 | 의미 |
| --- | --- |
| `stage` | request, model_discovery, model_wait, model_stream, search, response |
| `elapsed_ms` | 요청 시작부터의 전체 시간 |
| `stage_ms` / `step_ms` | 현재 단계 시간 / 해당 모델 step 시작부터의 시간 |
| `step` / `tool` | 모델 호출 단계 번호 / 실행한 검색·상세 조회 도구 이름 |
| `attempts` | 시도 순서대로 모델 단계, 모델명, HTTP 상태와 대기 시간(ms) |
| `category`, `code`, `upstream_status`, `timeout_kind` | 실패 원인 분류·코드·제공자 상태·시간 제한 종류 |

요청당 `request_complete` 또는 `request_failed` 한 건으로 집계한다. `first_text_ms`는 서버 첫 출력, `searches`는 병렬 실행을 포함한 도구별 소요 시간과 결과, `usage`는 단계별 종료 사유와 제공자가 반환한 토큰 수다. HTTP 응답을 얻지 못한 시도는 상태 코드가 없다.

예외 발생 시 `sdk_failure`의 `exception_chain`, `code`, `upstream_status`, `text_emitted`, `retry_model`을 확인한다. 기본 Gemini에서 검색 성공 후 HTTP 200 스트림이 첫 텍스트 전에 복구 가능한 오류로 실패하면 기존 근거만으로 다음 모델이 한 번 답변한다. `model_retry`에 재사용한 결과 수를 남긴다. 복구 성공 여부는 같은 ID의 최종 요약에서 확인한다.

오류 분류:

- 모델: `model_timeout`(first_chunk/step/chunk), `model_server_error`(예: upstream 503), `model_incomplete`, 제공자 권한·할당량 오류.
- 검색: `search_timeout`, `search_failed`. 실패를 검색 결과 0건으로 취급하지 않는다. 다른 조회로 복구할 수 있지만 성공한 조회가 하나도 없으면 답변을 확정하지 않고 검색 오류를 반환한다.
- 연결: `client_disconnected`, `connection_interrupted`, `provider_connection_failed`. 클라이언트에서도 SSE가 완료되기 전에 끊기거나 fetch가 실패하면 별도 연결 오류를 표시한다. 서버에 도달하지 않은 접속 실패는 서버 로그와 연결할 ID가 없을 수 있다.
- 전체 시간 제한: `request_timeout`. 총 180초 제한은 특정 제공자의 장애라고 단정하지 않는다.

개인 키 모델 요청은 **HTTP 응답 헤더를 받기 전**의 시간 초과·연결 오류 또는 HTTP 502/503/504에 한해 실패한 요청만 1회 재시도한다. 같은 직렬화 요청 본문과 Gemini thought signature를 그대로 재사용하며, agent나 DB 도구를 처음부터 실행하지 않는다. 최대 2번의 전송이므로 기존 HTTP 재시도와 중첩되지 않는다. 키·권한·할당량 오류와 사용자 취소는 재시도하지 않는다. HTTP 200 이후 스트림이 끊긴 경우도 자동 재전송하지 않아 부분 답변·도구 실행을 중복하지 않는다. 재시도 중에는 화면에 상태를 표시한다. 모델 목록 조회의 별도 재시도 정책은 이 변경 대상이 아니다. 오류 처리 중에는 진행 중인 모델 스트림도 중단해 불필요한 백그라운드 실행을 남기지 않는다.

이 기능은 실패 원인을 확인하기 위한 관측 정보다. 과거에 표시된 오류의 실패 단계는 소급해서 복원할 수 없다.

### 기본 Gemini 실호출 진단 사례 — 재시도 개선 전

- 호출 시각(UTC): `2026-12-21T00:21:05.692Z`. 운영 `/api/chat`에 기본 모드로 「강화학습을 활용한 최근 연구 추천」을 한 번 전송했다. 모델은 `gemini-3.8-flash`다.
- 요청 ID: `8c233a91-fad2-4276-be9d-a24c3dbe45a2`. HTTP 응답 시작 0.83초, 전체 실패까지 클라이언트 기준 81.83초. 추천 답변 텍스트는 생성되지 않았다.
- Worker 로그: 첫 모델 호출에서 HTTP 503(338ms), 자동 재시도에서는 HTTP 200(해당 시도 11.56초)을 받았다.
- 교수 검색은 1.386초, 논문 검색은 3.080초에 각각 성공했다. 두 검색은 병렬 실행됐다.
- 검색 결과를 전달한 두 번째 모델 호출이 HTTP 응답을 받지 못한 상태로 65초를 소모했다. 마지막 로그는 `stage=model_wait`, `step=2`, `stage_ms=65000`, `category=model`, `code=model_timeout`이다. `timeout_kind`는 unknown으로 기록됐으며, 경과 시간은 당시 단계 제한 65초와 일치한다.
- Worker는 처리된 오류 응답으로 정상 종료했다(`outcome=ok`, wall time 81.101초). 이 요청에서 확인한 병목은 DB 검색 이후의 Gemini API 대기 구간이다. 제공자 내부 처리와 네트워크 지연 중 세부 원인은 이 로그만으로 확정할 수 없다.
- 단일 실패 사례이며 평균 지연이나 장애율을 뜻하지 않는다. 같은 모델만 재시도하는 방식은 이 지연을 남길 수 있고, 다른 모델로의 fallback 또는 요청 크기 조절은 별도로 검증해야 한다.

실행 결과와 해당 요청만 추린 안전한 로그는 Git 제외 경로 `data/chat_live_diagnostics/production.json`, `production_logs.json`에 저장했다.

### 재시도 개선 후 운영 검증

- 운영 응답의 `X-Chat-Retry-Policy: single-pre-response`를 확인한 후 같은 질문을 한 번 전송했다. 호출 시작(UTC): `2026-12-21T00:39:01.379Z`. 요청 ID: `6ec15537-90b4-44e3-b087-d7115ffaeb87`.
- 첫 모델 단계 입력: JSON 본문 **8,607바이트 / 8,569문자**, 메시지 1개, 도구 결과 0개, 도구 스키마 5,639바이트. 추정 토큰 수를 실제 토큰 수로 표시하지 않았다.
- 첫 전송은 HTTP 응답 헤더를 받지 못한 채 65,000ms에 중단됐다. 즉시 같은 요청을 1회 재전송했고, 재전송은 75ms 만에 HTTP **429**를 반환했다. 추가 전송은 하지 않았다.
- 전체 클라이언트 시간은 **67.285초**, Worker 처리 시간은 65.081초였다. 최종 코드는 `model_quota_exceeded`이며 추천 답변은 생성되지 않았다. 429가 요청 속도·토큰·일일 할당량 중 어느 제한인지는 이 기록만으로 구분하지 않는다.
- 이번 실행은 검색 이전의 모델 단계 #1에서 끝나 DB 조회가 없었다. 따라서 검색 결과를 포함하는 모델 단계 #2의 실제 입력 크기는 이번 실행에서 확보하지 못했다. `model_retry.reused_tool_results=0`도 그 사실을 반영한다. 검색 결과가 커서 발생한 지연만으로 현재 현상을 설명할 수는 없다.
- 별도 유료 호출 없는 통합 검증에서는 모델 단계 #1의 DB 조회가 1번 실행된 뒤, 단계 #2 실패와 재시도를 강제로 재현했다. 재시도 본문 및 Gemini thought signature가 동일하고 DB 조회는 반복되지 않으며 최종 인용이 유지되는 것을 확인했다.

실제 결과와 해당 요청만 추린 로그: `data/chat_live_diagnostics/production_retry.json`, `production_retry_logs.json`. 개선 전 원본은 `before_retry.json`, `before_retry_logs.json`으로 보존했다. 이 운영 검증은 재시도가 실행됐다는 확인이며, 제공자 지연·429가 해결됐다는 의미는 아니다.

## MCP 재사용 범위

`chat-context.ts`는 공통 읽기 저장소이고, `chat-tools.ts`는 도구 설명·입력 스키마·실행 함수·근거 저장소다. 이 층은 향후 MCP 어댑터에서 재사용할 수 있다. 현재 웹은 제공업체의 네이티브 도구 호출을 사용하며, 외부 클라이언트용 MCP 서버 엔드포인트는 아직 공개하지 않는다.

## 화면과 Markdown

상단 독립 탭과 `/agent` 경로를 사용한다. 연결 설정은 입력창의 전송 버튼 옆 모델 버튼에서 연다. 기본 Gemini 또는 개인 Gemini·OpenAI·Claude 키를 선택한다. 사용 가능한 모델 목록에서 대표 모델군을 고르며 키/제공업체 변경·명시적 새로고침 때 조회한다. 매 질문마다 모델 목록을 다시 요청하지 않는다. 개인 키는 현재 탭 메모리만 사용하고 로그인·영구 키 보관·Infisical 연동은 없다. 목록에 있는 모델도 실제 프로젝트 권한·할당량에 따라 호출이 거부될 수 있다.

`chat-markdown.tsx` 하나를 모든 제공업체 응답에 사용한다. `react-markdown` + `remark-gfm`으로 문단·제목·강조·목록·인용·코드·표·취소선을 렌더링한다. 표는 독립 가로 스크롤을 제공하고 긴 추천은 번호 목록을 권장한다. raw HTML·모델 생성 이미지/임의 링크를 실행하지 않으며 검증된 논문 링크는 별도로 제공한다. 수식 전용 렌더러·실행형 다이어그램은 없다.

## 현재 자료의 한계

도구가 제공하는 것은 저장된 Bio·논문 메타데이터·초록·OpenAlex 키워드·교수 연결이다. CV/개인 홈페이지 링크가 있다고 그 전문을 모델에 전달하는 것은 아니다. 대화 중 Google 검색이나 논문 PDF 다운로드를 자동 실행하지 않는다. Google Search grounding은 별도 Bio 생성 배치의 기능이다.

관심 주제를 직접 연구한 논문과 AI 등을 조사 도구/방법으로 사용한 논문을 구분하도록 안내한다. 이름 기반 연결과 OpenAlex 식별 오류 가능성이 있고, 모델 답변도 저장 초록보다 강한 주장을 만들 수 있다. 출처 클릭/상세 조회로 근거를 점검할 수 있도록 한다. 저장 초록으로 논문 전문을 읽은 것처럼 답하지 않는다.

## 검증

`node scripts/test_chat.mjs`는 도구 검증·검색 재시도·참조 일관성·단계/시간 제한·중단 처리·제공업체 native tool-call 및 스트리밍 fixture·키 노출 방지·API origin/입력 제한을 검사한다. 추가로 503 재시도 소진, 모델 timeout 종류, DB 실패·timeout·복구, 연결 취소와 SSE 단절, 단계·시도별 시간 및 로그의 비밀 값 미포함을 모의 검증한다. 요청별 요약, 응답 전 재시도 1회 상한, Gemini의 동일 본문·thought signature 재전송, 실패한 두 번째 모델 요청을 재시도해도 DB 조회는 1번인 통합 사례를 검사한다. 기본 실행은 실제 유료 모델 호출이 아니다. `--live-db`는 공통 저장소의 실제 Neon 읽기 검증을 추가한다.

Bio/논문 생성·갱신은 [데이터 파이프라인](DATA_PIPELINES.md)과 [운영](OPERATIONS.md), 공개 화면 로딩은 [현재 구조](ARCHITECTURE.md)를 따른다.

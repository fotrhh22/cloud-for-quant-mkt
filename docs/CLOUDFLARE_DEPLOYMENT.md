# Cloudflare Workers Free

현재 Next.js 앱을 OpenNext로 Workers에 배포한다. Pages, R2, KV, Durable Objects, Cloudflare Images는 사용하지 않는다. Neon은 기존 HTTP 드라이버를 사용하고 월간 수집은 기존 GitHub Actions에 둔다. GitHub 저장소 연결 없이 CLI 배포도 가능하다.

## 준비된 설정

- `wrangler.jsonc`: Worker 이름 `quant-marketing-cloud`, `workers_dev`, Node.js 호환성, 정적 파일과 자기참조 서비스 바인딩.
- `open-next.config.ts`: 기본 Cloudflare 어댑터. 기존 `next dev`는 그대로 사용한다.
- `public/_headers`: Next 정적 해시 파일의 장기 캐시.
- `npm run cf:build`: Next 빌드와 Workers 번들 생성. 마지막 단계에서 OpenNext가 포함한 로컬 `.env` 값은 제거한다. 배포 시에는 런타임 Secret을 사용한다.
- `npm run cf:check`: 실제 업로드 없이 Wrangler dry-run.
- `npm run cf:preview`: 빌드된 Worker를 로컬에서 실행한다. 최초 실행에 `.env.local`의 `DATABASE_URL`을 읽어 `.dev.vars`에 저장하며 값을 출력하지 않는다. 기존 `.dev.vars`는 덮어쓰지 않으므로 연결을 변경할 때는 이 파일도 갱신한다.
- `npm run cf:deploy`: 빌드 후 실제 Cloudflare 배포. 아직 실행하지 않았다.

`.open-next`, `.wrangler`, `.dev.vars`는 Git에서 제외한다. `.dev.vars`는 로컬 전용이며 배포되지 않는다. 앱이 현재 필요한 런타임 Secret은 `DATABASE_URL` 하나다. OpenAlex/Gemini/OpenRouter 키는 웹사이트 배포에 필요하지 않으며 월간 수집 키는 GitHub Actions에서 관리한다.

## 로컬 검증

```sh
npm run cf:build
npm run cf:check
npm run cf:preview -- --port 8787
```

2026-12-12: Next.js 16.5.1, OpenNext 1.21.0, Wrangler 4.173.1로 빌드와 dry-run 통과. 로컬 Workers에서 Neon 연구 1,631건, 키워드 ID 필터, 저널 교차 필터, `/`, `/research`, 교수 상세와 프로필 API의 200 응답을 확인했다. 초기 dry-run 번들은 약 4.6 MiB, gzip 약 0.96 MiB였다. 공개 assets와 최종 배포 JS/JSON 모두에 로컬 자격증명 값이 포함되지 않았음을 검사했다. 로컬 Secret을 통해서도 Neon 조회와 키워드 필터가 동작함을 재확인했다.

로컬 응답 시간은 네트워크 대기를 포함하는 경과 시간이다. Workers의 배포 환경 CPU 시간이나 Free 적합성 보증이 아니다.

## 계정 연결과 실제 배포

Cloudflare 계정의 Workers 플랜을 **Free**로 유지한다. 결제 플랜 변경이나 유료 부가 서비스 생성은 이 설정에 포함하지 않는다.

```sh
npx wrangler login
npx wrangler secret put DATABASE_URL
npm run cf:deploy
```

`secret put` 입력창에는 기존 Neon pooled 연결 문자열을 붙여넣는다. 셸 명령 인수나 저장소에 값을 넣지 않는다. Worker가 아직 없으면 CLI에서 생성을 안내할 수 있다. 배포 후 주소는 `https://quant-marketing-cloud.<계정-subdomain>.workers.dev`이며 별도 도메인 구매는 필요 없다.

배포 후 대시보드에서 메인 화면·검색·교수 상세에 대한 CPU 사용량과 오류를 확인해야 한다. Workers Free의 하루 100,000 요청·요청당 CPU 10ms 한도는 로컬 테스트로 검증되지 않는다. 한도에 걸리면 유료로 전환하지 않고 정적 화면/데이터 캐시 등 무료 운영에 맞는 구조 변경을 우선 검토한다. Neon과 향후 AI API의 무료 한도/요금은 별도다.

공식 문서:
- https://opennext.js.org/cloudflare/get-started
- https://developers.cloudflare.com/workers/platform/limits/
- https://developers.cloudflare.com/workers/configuration/routing/workers-dev/

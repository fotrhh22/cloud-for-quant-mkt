# Gemini Bio·최근 연구 API

구현: `scripts/generate_faculty_profiles.py`. Gemini Developer API의 `generateContent`를 직접 호출한다. 모델 기본값은 `gemini-3.8-flash`, 인증은 서버 환경 또는 `.env.local`의 `GEMINI_API_KEY`다. 추가 패키지 설치는 없다. 키를 URL·로그·저장 결과에 넣지 않는다.

## 호출 경로

1. Bio: 이름·대학·공식/개인 홈페이지·영어 seed query → Google Search grounding → 영어 Bio.
2. Bio 번역: 영어 Bio만 → 한국어. 검색 도구는 없다.
3. 최근 연구: 필터 통과 OpenAlex 논문 중 최근 3년 최대 8편 → 영어 문단 + `paper_refs`.
4. 최근 연구 번역: 영어 문단과 문단 ID만 → 한국어. 검색/Bio 입력은 없다.

교수당 최대 4회다. 최근 논문이 없으면 최근 연구 두 호출을 모두 생략하고 빈 sections와 내부 상태를 저장한다. 초록 누락 등은 `internal_limitations`에만 저장한다. 본문에는 불필요한 자료 부족 안내를 넣지 않되 제목만으로 연구 결과·방법을 추정하지 않는다.

AI의 `paper_refs`가 입력 목록에 있는지 검증한 뒤, 코드가 해당 논문의 DB 제목·URL·DOI·Work ID를 연결한다. 번역 모델은 논문 ID나 URL을 편집하지 않는다. 프론트엔드는 `sections[].text_ko` 다음에 `sections[].papers`를 제목 링크로 렌더링하면 된다. 이번 작업은 생성 코드와 로컬 결과 저장까지이며 Neon/화면 반영은 하지 않는다.

## 실행

기본 실행은 비용이 없는 dry-run이다.

```sh
python3 scripts/generate_faculty_profiles.py --name 'Anita Elberse' --name 'Bradley Shapiro' --name 'Anna Tuchman'
```

실제 호출은 `--execute`를 명시한다.

```sh
python3 scripts/generate_faculty_profiles.py --name 'Bradley Shapiro' --execute
python3 scripts/generate_faculty_profiles.py --all --part recent --execute
```

전체 최초 생성: `--all --execute`. 선택: `--part bio|recent|all`. 동명이인은 `--faculty-id` 사용. 실패 시 같은 명령을 재실행하면 저장된 단계부터 재사용한다. `--refresh`는 성공한 단계도 새로 과금되므로 강제 재생성에만 사용한다.

저장 위치: `data/faculty_profiles/{faculty_id}/`.
- `bio-en.json`, `bio-ko.json`, `research-en.json`, `research-ko.json`: 입력 해시·모델·생성일·API 응답·토큰 사용량.
- `profile-all.json` 또는 `profile-bio.json` / `profile-recent.json`: 검증된 영어·한국어·출처 결과. 부분 실행이 다른 결과를 덮어쓰지 않는다.

Bio의 실제 `webSearchQueries`, `groundingChunks`, `groundingSupports`, `searchEntryPoint` 등 전체 grounding metadata를 보존한다. 실제 실행어와 요청한 seed query는 구분한다. grounding offset은 영어 원 응답 기준이며 한국어 문장에 그대로 적용하면 안 된다. 화면 연동 시 Google 검색 attribution 표시 요구사항도 적용해야 한다. 출처·support가 없거나 응답이 중단되면 Bio를 게시 가능한 결과로 저장하지 않는다. 단, 출처가 있다는 검사만으로 모든 문장의 사실성이 보장되지는 않는다.

각 단계는 모델·프롬프트 버전·실제 입력의 해시로 캐시한다. 월별 기준일만 바뀌고 선택된 논문이 같으면 최근 연구 호출을 재사용한다. 논문·초록·키워드가 바뀌면 해당 영어 요약을 갱신하고, 영어 출력이 달라지면 번역도 갱신한다. HTTP 자동 재시도는 하지 않는다. 기본은 순차 실행이며 `--workers 8`로 최대 8명 병렬 처리가 가능하다. 실패 후 명시적으로 재실행하면 성공 단계는 캐시로 재사용하고 검증에서 거부된 응답은 보존 후 다시 생성한다. 월별 Actions에 이 생성 작업을 연결하지는 않았다.

## 예상 비용 (2026-12-12 확인)

Gemini 3.8 Flash Standard: 입력 100만 토큰당 $0.75, 출력·thinking 100만 토큰당 $3.75. 2027-01-01부터 각각 $1.50 / $7.50. Google Search는 Gemini 3 이상 모델 전체 공유 월 5,000 검색 요청 무료, 초과 검색 요청당 $0.014다. grounding은 무료 API 티어에서 제공되지 않으므로 결제 활성화가 필요하다. 검색 무료 할당과 토큰 과금은 별개다.

추정 가정(실측 아님):
- Bio 영어+번역 합계: 입력 2,000~4,000, 출력·thinking 1,000~2,000 토큰/교수.
- 최근 연구 영어+번역 합계: 입력 4,000~8,000, 출력·thinking 1,000~2,000 토큰/교수.
- Bio 검색은 교수당 2~5회 실행한다고 가정. seed query 두 개가 실제 검색 두 번을 보장하지 않는다.

현재 dry-run: 전체 331명, 최근 3년 논문이 있는 교수 238명. 최초 최대 1,138회 모델 호출(331×2+238×2).

| 대상 | 2026-12-31까지 | 2027-01-01 이후 |
|---|---:|---:|
| 3명 검증(Bio 3명+최근 연구 2명, 최대 10회) | $0.03~0.06 | $0.06~0.12 |
| 최초 전체(Bio 331명+최근 연구 238명) | $3.34~6.69 | $6.69~13.38 |
| 최근 연구 238명 모두 재생성 | $1.61~3.21 | $3.21~6.43 |

위 표는 토큰 비용이다. 최초 검색 662~1,655회 가정은 공유 무료 할당이 남아 있으면 추가 $0, 전부 소진됐다면 추가 $9.27~23.17. 실제 검색 횟수와 검색으로 유입되는 문맥, thinking 토큰에 따라 비용이 달라진다. 월별 운영은 선택 논문에 변화가 있는 교수만 다시 호출하므로 전체 재생성 비용보다 줄어든다. 위 범위는 예산 상한이 아니다. 실호출 후 저장된 usageMetadata와 청구 내역으로 보정해야 한다.

공식 근거: [Gemini 요금](https://aistudio.google.com/docs/pricing#gemini-3.8-flash), [Google Search grounding](https://aistudio.google.com/docs/google-search), [generateContent](https://aistudio.google.com/api-reference/generate-content).

검증: 외부 호출 없는 단위 테스트로 검색 입력 분리, 논문 ID 검증, 번역 ID 보존, 캐시 재사용, 최근 자료 없음, grounding 부재/중단 응답 거부를 확인한다. 직접 Gemini API 실호출은 아직 실행하지 않았다.


## 2026-12-12 Neon·프론트엔드 반영

완료된 154명 영어/한국어 Bio를 `quant_mkt.faculty_biographies`에 반영했다. `scripts/sync_faculty_biographies.py --execute`가 검증된 로컬 결과만 원자적으로 upsert한다. 기본은 dry-run이며 예상 인원은 `--expected`로 검증한다. 공식 학력·소속·연구물 테이블을 덮어쓰지 않는다. 별도 Bio 테이블이므로 월별 연구 projection 갱신으로 사라지지 않는다.

`/api/faculty/{id}/profile`은 연구 목록과 Bio만 반환하며 원 API 응답 전체를 브라우저에 전송하지 않는다. 교수 상세는 `/faculty/{id}` 독립 URL이고, About이 Research 위에 배치된다. 저장된 영어 원문과 AI 생성 표시를 제공한다. 프론트엔드의 언어 전환 버튼은 제거했으며 별도 번역 기능은 추가하지 않았다. 사용자 요청으로 Sources 목록과 Google 검색 영역은 화면에서 제거했으며, 출처·검색 메타데이터는 Neon에 보존한다. 아직 생성하지 않은 177명은 About을 표시하지 않는다. 추가 생성 배치는 중단된 상태다.

목록 복귀와 뒤로/앞으로 버튼을 제공한다. 사용자 요청에 따라 화면 전환·새로고침 시 검색/필터와 스크롤 위치는 초기화한다. 키워드는 직접 선택한 현재 화면에서만 적용하고 URL에 저장하지 않는다. 챗봇의 자동 스크롤도 제거했다. 기존 `?faculty=` 링크는 상세 경로로 연결된다.

## Resume remaining Bio generation from a terminal

2026-12-12 local verification: 154 completed English/Korean Bio records, 177 remaining out of 331.

```sh
cd /Users/hunhokang/Downloads/quant_mkt
python3 -u scripts/run_bio_batch.py --workers 4
```

The batch runner skips completed `profile-bio.json` records. Each remaining professor gets an English Bio with Google Search grounding, then a separate Korean translation. Successfully cached stages are reused after a failure. HTTP 503 is recorded separately and retried after 30, 90, 180, and 300 seconds; validation failures get one retry after 30 seconds. Other failures are recorded; configuration errors stop scheduling new professors. Rerun the same command to resume. This calls the paid Gemini API; no generation was started as part of the frontend language cleanup.

Progress: `data/faculty_profiles/bio-batch-state.json`. Errors: `bio-503-errors.json`, `bio-other-errors.json`, `bio-batch-errors.json`. API responses and both languages stay in each faculty's folder. The script does not update Neon automatically.

After all 331 have completed, validate and import:

```sh
python3 scripts/sync_faculty_biographies.py --expected 331
python3 scripts/sync_faculty_biographies.py --expected 331 --execute
```

The first command is read-only/dry-run and checks the expected local completed count. The second upserts both languages into Neon. The current frontend continues to show English; saving a Korean translation does not reintroduce Korean UI labels.

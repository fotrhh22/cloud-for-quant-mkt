# GitHub Actions: OpenAlex 월별 갱신

구현 파일: `.github/workflows/monthly-openalex.yml`.

- 매월 1일 UTC 00:17 = KST 09:17 실행. GitHub 사정에 따라 시작이 지연될 수 있다.
- Actions 화면의 Run workflow로 수동 실행 가능.
- 같은 갱신 작업은 동시에 실행하지 않는다. 실행 제한 90분.
- 소스는 읽기 권한만 사용하며 결과를 git에 자동 커밋하지 않는다.
- 전체 교수의 연구·원래 키워드를 갱신한다. 기존 20명 전용 호출이 아니다.

## 활성화

이 폴더는 현재 Git 저장소/원격 GitHub 연결이 없는 로컬 작업 폴더다. 파일 생성만으로 원격 일정이 활성화되지는 않는다. 프로젝트를 GitHub 기본 브랜치에 올리고 Repository → Settings → Secrets and variables → Actions에 다음을 등록한다.

| Secret | 용도 |
| --- | --- |
| OPENALEX_API_KEY | 연구물 조회 |
| DATABASE_URL_DIRECT 또는 DATABASE_URL | 기존 Neon DB 읽기·갱신. 둘 중 하나 필수 |

로컬 .env/.env.local은 커밋하지 않는다. GitHub가 기본 브랜치의 workflow를 읽으면 예약 실행이 가능해진다. 초기에는 Run workflow로 성공 보고서를 확인한다. 이 작업에서는 push/원격 실행/Secret 등록을 수행하지 않았다.

## 실제 경로

1. Python과 PostgreSQL client 준비, Secret 존재 확인, 필터/집계/갱신 가드 테스트.
2. Neon의 교수/대학/기존 조회 메타데이터를 작업 폴더로 가져온다. 과거 CV PDF·HTML 전체가 git에 들어 있을 필요가 없다.
3. 전체 교수 Author ID 우선/없으면 이름으로 모든 출판 연구 페이지를 새로 조회한다.
4. 기존 게재처·텍스트 필터, 중복 제거, 원래 키워드 단순 집계를 적용한다. 사진·CV·소개 링크 같은 기존 교수 메타데이터는 보존한다. Neon도 연구 관련 JSON 필드만 병합하므로 실행 중 다른 관리자가 갱신한 프로필을 옛 snapshot으로 덮어쓰지 않는다.
5. 교수 ID 집합이 달라졌거나, 기존 논문이 있던 교수가 0건이 되거나, 4편 이상 보유 교수의 논문이 절반 미만으로 줄거나, 전체 연결이 20% 이상 줄면 Neon 반영 전에 중단한다.
6. 통과한 전체 연구 결과를 Neon 트랜잭션으로 반영한다. 규칙 판정 이력은 후속 동기화한다.
7. 완료/실패·적용 여부·수량·실패 단계가 Actions Summary와 14일 보존 JSON artifact에 남는다. 본문/비밀 키 전체를 artifact로 올리지 않는다.

대량 감소가 정당한 경우 원인을 검토한 뒤 수동 실행의 `allow_large_drop`로만 가드를 우회할 수 있다. 실패하면 이전 Neon 데이터는 주 연구 import 전까지 유지된다. import 성공 후 이력 동기화만 실패한 경우 보고서의 synced 값은 true이고 작업은 실패로 표시된다.

기존 worker 실행:

```sh
python3 scripts/refresh_research.py --all --refresh --sync --bootstrap-neon
```

`--bootstrap-neon`은 전체 모드에서만 지원한다. 작업 폴더의 로컬 카탈로그/조회 결과를 Neon 기준으로 재작성한다. 로컬에서 실행할 때는 이 효과를 알고 사용한다. 스케줄 job은 매번 새 runner에서 실행된다.

신규 교수 발견은 이 작업과 별개다. 현재 Neon에 등록된 교수 전체를 갱신하며 대학 명단을 자동 발견/추가하지 않는다. 공식 명단 비교·신규 임용·소속 이동 처리는 SERVICE_MAINTENANCE.md의 후속 roster 작업이다.

공식 참고: [GitHub schedule 이벤트](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## 저널 전체 논문 월간 갱신

워크플로: `.github/workflows/monthly-journals.yml`. 실행 코드: `scripts/refresh_marketing_journals.py`.

- 매월 1일 00:37 UTC / 09:37 Asia/Seoul. `workflow_dispatch`로 수동 실행도 가능하다.
- Repository Secrets: `OPENALEX_API_KEY`, `DATABASE_URL_DIRECT` 또는 `DATABASE_URL`. Crossref는 키가 필요 없다.
- 기본 브랜치에 워크플로와 실행 스크립트, `data/openalex_venue_policy.json`, `db/migrations/009_marketing_journal_library.sql`이 있어야 한다.
- 기존 Neon의 6개 저널·교수 명단을 기준으로 실행한다. 로컬 `faculty_catalog.json`이나 이전 수집 JSON은 필요 없다.
- 현재일에서 달력 기준 3개월 전까지 재조회한다. 예: 2026-12-12 실행 → 2026-09-12~2026-12-12. 월말은 해당 월의 마지막 날짜로 보정한다.
- Crossref 수집 → OpenAlex 보완 → 최신 Neon 교수 ID/이름/기존 DOI 연결로 교수 매칭 → 검증 → Neon upsert 순서다.
- 최근 조회 범위와 데이터 정규화 범위는 분리한다. 2023년에 온라인 공개되고 최근 호에 편입된 논문을 최신 월로 잘못 옮기지 않는다.
- API 페이지 수신 불완전 시 DB를 변경하지 않는다. 재조회된 논문만 upsert하고 3개월 밖 기존 논문은 삭제하지 않는다. 이번 응답에 빠진 기존 초록·키워드·권호·교수 연결은 보존한다.
- 단일 DB 트랜잭션과 advisory lock으로 반영하며 실패 시 롤백한다. 동일 파일/동일 실행을 다시 적용해도 중복 DOI가 생기지 않는다.
- 결과는 Actions Summary와 14일 보존 `last-run.json` artifact에 남긴다. 원 응답·SQL·환경변수·키는 artifact에 올리지 않는다.

사용자 요청에 따라 이번에는 **파일만 준비했고 GitHub 업로드·Secrets 등록·예약 활성화는 하지 않았다**.

로컬 명령:

```sh
# 실행 예정 범위만 확인 (네트워크/DB 호출 없음)
python3 scripts/refresh_marketing_journals.py
# 실제 API 수집과 SQL 실행 검증 후 ROLLBACK
python3 scripts/refresh_marketing_journals.py --execute --validate-sql
# 실제 API 수집과 Neon COMMIT (워크플로가 사용하는 명령)
python3 scripts/refresh_marketing_journals.py --execute --sync
```

2026-12-12 검증: 최근 3개월 6개 저널에서 161건 재수집, 모든 API 페이지 검증 통과. Neon에서 161건 upsert를 실행한 뒤 ROLLBACK했고 전체 1,843건/연구 1,631건이 유지됨을 확인했다. 실제 예약 실행 성공을 확인한 기록은 아니다.

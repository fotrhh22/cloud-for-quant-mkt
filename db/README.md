# Neon / PostgreSQL

기준: 2026-12-14. 서비스는 `quant_mkt` 스키마를 사용한다. 현재 웹의 주 조회 경로는 정규화 테이블 전체를 합치는 초기 뷰가 아니라 교수 JSON projection·영어 Bio·저널 라이브러리다.

## 현재 사용 테이블

| 테이블 | 용도 |
| --- | --- |
| `universities`, `faculty`, `affiliations` | 대학·교수 ID·소속 기준 관계 |
| `directory_universities` | 대학 표시/수집용 payload. 정적 화면 범위는 별도 코드 snapshot |
| `directory_faculty_records` | 교수 기본정보·링크·출판 연구·검색용 OpenAlex 키워드 projection |
| `directory_import_runs` | 전체 카탈로그 import 해시·수량 기록 |
| `faculty_biographies` | 영어/한국어 Bio·원 payload·생성 근거 |
| `faculty_openalex_sync`, `openalex_work_records`, `openalex_venue_policies` | 교수 연구 조회 상태·원 연구 레코드·게재처 정책 |
| `research_ai_review_queue` | 과거 명칭을 유지하는 연구 판정 이력. 현재 종합 저널 판정은 텍스트 규칙 |
| `marketing_journals`, `journal_articles` | 6개 저널과 2022년부터의 논문·서지·초록·키워드·검색 인덱스 |
| `journal_article_faculty`, `journal_collection_runs` | 논문↔교수 연결·수집 이력 |

초기 스키마의 `education`, 공통 taxonomy, evidence/summary 관련 테이블과 seed는 과거 조사/호환 구조를 포함한다. 테이블이 존재한다고 현재 UI 기능이나 검색 공급원이라는 뜻은 아니다. 별도 Education UI·공통 Topic/Method 태깅·임베딩 검색은 사용하지 않는다. 이번 문서 정리에서 테이블·연구 데이터는 삭제하지 않았다.

## 새 빈 개발 DB 구축

운영 중인 DB에 `schema.sql`을 다시 실행하지 않는다. 이 파일과 일부 초기 migration은 반복 적용을 전제로 하지 않는다. 적용 이력 관리는 수동이다. 실제 연결 값은 서버 `.env.local`에 두고 명령 인수에 넣지 않는다. 아래 helper는 `psql` 설치가 필요하며 direct URL이 있으면 우선 사용한다.

```sh
python3 scripts/neon_db.py db/schema.sql
for migration in db/migrations/*.sql; do
  PGOPTIONS='-c search_path=quant_mkt,public' python3 scripts/neon_db.py "$migration"
done
python3 scripts/neon_db.py db/seeds/001_universities.sql
```

명시적 search_path는 한정되지 않은 옛 migration의 테이블을 `public`에 잘못 만들지 않기 위해 필요하다. 실제 데이터는 별도 백업/검토된 카탈로그가 필요하다. Git clone과 스키마 실행만으로 교수·Bio·논문 전체가 복원되지는 않는다.

- `002_directory_catalog.sql`: 앱 projection.
- `004`·`005`·`006`: OpenAlex 저장·범위·판정 이력.
- `008_faculty_biographies.sql`: Bio.
- `009_marketing_journal_library.sql`: 저널·논문·교수 연결과 인덱스.
- `001`·`003`: 초기 프로필/학력 근거 구조. 현재 웹 학력 기능을 활성화하지 않는다.

`002_keywords.sql`은 폐기한 공통 키워드 초안, `003_compiani_pilot.sql`은 초기 1명 파일럿이다. 현재 운영 데이터 초기화 명령에 넣지 않는다.

## 데이터 적재·업데이트

월간 갱신은 [운영 문서](../docs/OPERATIONS.md)의 `refresh_research.py`, `refresh_marketing_journals.py`를 우선한다. 연구/저널 부분만 갱신하며 검증 가드와 트랜잭션을 사용한다.

`sync_faculty_catalog.py`는 기존 로컬 카탈로그를 전체 import하는 과거 명령으로 35개 대학·331명 검사가 있고 projection 전체를 덮어쓸 수 있다. 일상적인 연구 갱신·신규 교수 추가에 무심코 실행하지 않는다. 교수 ID와 최신 Bio/링크·다른 수정의 보존을 먼저 검토한다.

Bio는 `sync_faculty_biographies.py --expected N`으로 검증하고 `--execute`로 실제 upsert한다. 영어·한국어·원 근거는 저장하지만 현재 UI 응답은 영어만 사용한다.

저널 전체 수집의 exporter는 `db/seeds/010_marketing_journals_2022_2026.sql`을 생성한다. 수집 완료 후 SQL 적재가 필요할 때:

```sh
python3 scripts/neon_db.py db/migrations/009_marketing_journal_library.sql
python3 scripts/neon_db.py db/seeds/010_marketing_journals_2022_2026.sql
```

이는 실제 DB 쓰기다. 기본 대학/교수와 해당 FK가 먼저 존재해야 한다. 기존 파일은 특정 시점의 snapshot이므로 최신 데이터를 원하면 먼저 collector/exporter를 실행한다. 월간 운영은 전체 snapshot 대신 증분 updater를 사용한다.

## 읽기·검증

웹은 `catalog.ts`, `research.ts`, Copilot은 `chat-context.ts`의 제한된 읽기 도구로 접근한다. 모델에 DB 비밀 키·임의 SQL 실행 권한을 주지 않는다. 서버 연결을 브라우저에 노출하지 않는다.

```sh
node scripts/test_public_data.mjs --live-db
node scripts/test_chat.mjs --live-db
```

두 명령은 실제 Neon 읽기 검증을 포함한다. 스키마 생성/수집/데이터 import 검사가 아니다. `validate_profile_schema.py`와 `db/checks/`는 초기 구조용 별도 임시 PostgreSQL 검사이며 현재 웹 기능의 전체 회귀 테스트로 간주하지 않는다.

데이터 포함·결측·이름 fallback·키워드 기준은 [데이터 파이프라인](../docs/DATA_PIPELINES.md)을 따른다.

## 연구실·센터

`010_research_organizations.sql`은 `research_organizations`, `research_organization_faculty`, `research_organization_imports`를 만든다. 조직과 대학, 현재 교수 관계는 FK로 연결하고 과거·보류·전체 조사 근거는 조직 payload에 보존한다. 현재 관계 테이블은 Director / Member / Affiliate / Fellow만 허용한다.

```sh
python3 scripts/sync_research_labs.py
python3 scripts/sync_research_labs.py --execute
node scripts/test_labs.mjs
```

기준은 `data/research_labs.json`의 46개 조직, 현재 교수 71명·82건이다. import는 트랜잭션과 수량 검사로 보호하며 기존 교수·Bio·논문 테이블을 변경하지 않는다. 공개 `/api/labs`는 간결한 영어 표시문과 현재 관계만 제공한다.

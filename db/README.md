# Neon 초기 SQL

`schema.sql`이 기준 스키마다. PostgreSQL 15+ 및 Neon을 대상으로 한다. `quant_mkt` 스키마를 만들며 한 번만 적용한다. 전체 파일은 트랜잭션으로 적용되므로 오류 시 부분 생성되지 않는다.

## 적용 순서

빈 개발 DB에만 아래 순서로 실행한다. 연결 문자열은 로컬 환경변수로 전달하며 로그에 출력하지 않는다. `.env`를 psql이 자동으로 읽지는 않으므로 안전하게 환경변수를 로드한 뒤 실행한다.

```sh
psql "$DATABASE_URL_DIRECT" -X -v ON_ERROR_STOP=1 -f db/schema.sql
psql "$DATABASE_URL_DIRECT" -X -v ON_ERROR_STOP=1 -f db/migrations/001_profile_sources.sql
psql "$DATABASE_URL_DIRECT" -X -v ON_ERROR_STOP=1 -f db/seeds/001_universities.sql
psql "$DATABASE_URL_DIRECT" -X -v ON_ERROR_STOP=1 -f db/seeds/002_keywords.sql
```

seed는 충돌 시 기존 행을 보존해 반복 실행 가능하다. 수정된 seed로 기존 값을 덮어쓰지 않는다. 변경은 별도 UPDATE/마이그레이션으로 관리한다. 현재 파일 작성과 로컬 검증만 수행하며 원격 Neon은 변경하지 않는다.

## 구조

| 묶음 | 테이블 |
| --- | --- |
| 대학·교수·학력 | institutions, universities, faculty, faculty_identifiers, affiliations, education |
| 연구·초안·출판본·저자 | research_works, work_versions, work_authors |
| 출처·수집 원문·발췌 | sources, source_snapshots, evidence |
| 사진·로고·CV·PDF | assets |
| 주제·방법론·한영 동의어 | keywords, keyword_aliases, faculty_keywords, work_keywords |
| 교수별 AI 요약과 근거 | faculty_summaries, summary_citations |
| 사실 검증·충돌·누락·업데이트 | fact_assertions, faculty_coverage, collection_jobs, review_queue |
| 프로필 원문·학력 근거 | faculty_profile_sections, education_evidence |
| 사이트/API 연구물 대조·필드 수집 상태 | research_source_entries, research_reconciliations, faculty_field_observations |

조사 대상 대학과 학력 기관을 분리해 35개교 외 학교 학위도 저장한다. 한 교수의 복수 소속과 과거 이력을 보존한다. 저자는 연구 버전별로 저장해 초안/출판본에서 저자가 바뀌는 경우를 지원한다. 사진과 PDF의 binary는 DB에 넣지 않고 파일 경로와 출처만 저장한다.

`public_faculty`는 이름·Quant/Hybrid 판정·현재 소속의 승인 근거를 확인한다. 소속 근거 assertion의 field_key는 `appointment`, value는 `university_id`, `title_raw`, `academic_rank`, `is_current`를 포함하는 JSON이다. `faculty_directory`는 검증된 대학별 교수 목록이며 AI 요약은 포함하지 않는다. 상세 API만 요약을 가져온다. 뷰 이름은 공개 DB 권한을 뜻하지 않는다.

## 수집 후 저장 방식

공식 사이트에서 직접 조사한 데이터도 동일한 테이블에 넣을 수 있다. 학교별 크롤러 구현이 선행되어야 하는 구조는 아니다.

1. 대학과 공식 목록 source를 찾는다.
2. 후보 faculty와 affiliation을 pending으로 저장한다.
3. 원문 snapshot과 위치/발췌 evidence를 저장한다.
4. fact_assertions에 이름·소속·학력·판정 근거를 기록하고 검토한다.
5. 이름·소속·분류를 확인한 교수만 included로 전환한다.
6. 사진·CV·학력·연구물·키워드를 추가한다. 미확인은 NULL/coverage로 남긴다.
7. 원문 근거를 연결한 AI 요약을 생성하고 검증 후 current로 전환한다.

Neon의 테이블/컬럼은 `quant_mkt.faculty`처럼 스키마를 명시해 사용한다. 이름 중복은 허용하고 slug는 유일하게 부여한다. 실제 연구물을 수집하기 전 교수 수나 논문 수를 임의 생성하지 않는다.

## 실제 수집 파일럿과 로컬 검증

`migrations/001_profile_sources.sql`은 기본 스키마 적용 후 한 번 실행한다. 기존 기본 스키마만 적용한 개발 DB에도 실행할 수 있다. 적용 이력 관리는 아직 수동이다.

`seeds/003_compiani_pilot.sql`은 실제 공식/개인 페이지를 대조한 Giovanni Compiani 1명의 개발용 데이터다. 일반 seed와 달리 실제 교수·학력·연구 항목을 포함하므로 선택적으로 적용한다. 생성 입력과 원문은 `data/collection/2026-12-10/`에 있으며 `scripts/build_pilot_sql.py`로 다시 생성한다. 원격 Neon에는 아직 적용하지 않았다.

PostgreSQL 실행 파일이 설치된 로컬에서 `python3 scripts/validate_profile_schema.py`로 스키마, migration, 기본 seed, 파일럿 반복 적재, 기존 smoke 검사, 새 관계 제약 검사를 재현한다. 이 검사는 `.env`를 읽지 않고 임시 Unix socket DB만 사용하며 종료 후 제거한다. 일반 앱에서는 외부 DB owner 연결을 사용하지 않는다.

사이트 원문의 Research Interests와 faculty Keywords를 구분하고, 논문 키워드는 `research_source_entries.keywords_raw`에 보존한다. 정규화한 교수 키워드의 `origin_kind`에는 선언된 관심분야/키워드/연구 기반 추론을 표시한다. `research_reconciliations`의 matched는 API 서지 매칭이며 전체 교수의 공개 승인이나 연구 내용 검증을 뜻하지 않는다.

전체 수집 상태와 미완료 범위는 [수집 검증 보고서](../docs/COLLECTION_VALIDATION.md)에 기록했다.

## 서비스에서 추가로 지킬 규칙

- 사실 변경, assertion 승인/이전 주장 처리, 관련 요약 stale 표시는 하나의 트랜잭션으로 실행.
- 새 요약의 모든 핵심 주장에 citations가 있는지 검사하고 기존 current 교체도 트랜잭션 처리. SQL은 근거의 의미를 검증하지 못한다.
- verified 태그, 승인 저자 매칭, 검증된 연구물만 사용자 검색/챗봇에 사용. 같은 분류 내 OR, 분류 간 AND이며 결과 교수는 DISTINCT 처리.
- asset 제공 시 인물 일치·권리·검증 상태를 확인. rights_status=unknown은 재사용 허가가 아니며 placeholder로 처리.
- 외부 원문 변경을 확인할 때 매번 새 snapshot을 만들지 않고 source+hash로 중복 제거. last_checked_at/last_success_at은 별도로 관리.
- 학력에 없는 연도·전공을 추정하지 않는다. 소속의 연도만 알려진 경우 임의 날짜를 만들지 않는다.
- DB owner URL은 서버에서만 사용. 배포 시 웹/챗봇은 최소 읽기 권한, 수집 worker는 쓰기 권한으로 분리. 임의 SQL을 챗봇에 노출하지 않는다.

이 초기 버전은 전문 검색과 pg_trgm을 포함한다. pgvector/RAG 문서 조각은 모델·차원 결정 후 별도 마이그레이션으로 추가한다. 아직 앱·ORM이 없으므로 SQL을 유일한 기준으로 사용한다.

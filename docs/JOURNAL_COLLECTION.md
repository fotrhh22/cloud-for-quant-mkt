# 6개 마케팅 저널 전체 수집

대상: Marketing Science, Journal of Marketing Research, Journal of Marketing, Quantitative Marketing and Economics, International Journal of Research in Marketing, Journal of Retailing.

## API 호출

Crossref 공개 REST API는 키나 가입이 필요 없다. 저널 메타데이터에서 인쇄/온라인 ISSN을 함께 확보하고, `/works`를 ISSN으로 필터링한다. 동일한 `issn:` 필터의 반복은 OR, 발행일 조건과는 AND다. 온라인·인쇄·일반 발행일을 각각 조회해 DOI로 합친다. 페이지당 최대 1,000건을 받고 cursor로 끝까지 수집한다.

간단한 조회 예(실제 수집 스크립트는 온라인 ISSN도 포함):

```sh
curl 'https://api.crossref.org/journals/0732-2399/works?filter=from-pub-date:2022-01-01,until-pub-date:2026-12-12&rows=1000'
```

OpenAlex는 기존 `.env.local` 또는 `.env`의 `OPENALEX_API_KEY`를 읽어 Authorization 헤더에 넣는다. 저널 Source ID·기간으로 전체 조회한 뒤 Crossref에서만 나온 DOI를 묶음 조회해 보완한다. 새 API 키 입력, LLM, 임베딩, PDF 다운로드는 없다. 응답 페이지는 캐시하며 `--refresh`를 지정했을 때만 다시 요청한다.

공식 문서: [Crossref REST API](https://github.com/CrossRef/rest-api-doc), [OpenAlex 필터](https://help.openalex.org/api/filtering/).

## 실행과 결과

```sh
# 기본은 dry-run
python3 scripts/collect_marketing_journals.py --start 2022-01-01 --end 2026-12-12
# 실제 수집. 기본 2개 저널 병렬.
python3 scripts/collect_marketing_journals.py --start 2022-01-01 --end 2026-12-12 --execute
# SQL 파일 생성. DB에는 쓰지 않는다.
python3 scripts/export_marketing_journal_sql.py
```

`data/journal_collection/catalog.json`에 통합 결과, 저널별 JSON에 조회 건수·오류·제외 사유, `raw/`에 원 메타데이터, `cache/`에 Crossref 원 응답 페이지를 저장한다. OpenAlex 원 응답 페이지는 기존 `data/openalex_collection/cache/`에 저장한다. `report.json`은 연구 항목 기준 누락과 API 페이지별 건수 검증, `missing_metadata.json`은 개별 레코드의 누락 목록이다.

범위는 온라인 또는 정식 인쇄 발행일이 2022-01-01~2026-12-12 안에 들어오는 논문이다. 온라인이 이전 연도라도 정식 발행이 범위 안이면 포함한다. 월별 그룹은 범위 안 온라인 날짜를 우선하고, 없으면 인쇄/일반 발행일을 사용한다. 원 온라인/인쇄 날짜와 날짜 정밀도를 별도로 보존한다. 연도만 제공된 경우 월을 추정하지 않는다. 미래 날짜만 존재하는 논문은 포함하지 않는다.

저널 논문·리뷰를 확보하고 편집위원 명단, 공지, 정정, 철회, 저자 소개, 심사자 감사 등을 `is_research=false`로 구분한다. 해당 메타데이터도 삭제하지 않고 보관한다. 제목 규칙 및 제공된 OpenAlex 유형에 따른 분류이며 출판사 목차를 사람이 대조한 분류가 아니다.

교수 연결은 기존 논문의 동일 DOI → 등록 OpenAlex Author ID → 이름/별칭 순이다. 이전에 정한 이름 기반 fallback을 유지하며 연결 근거를 저장한다. 교수 연결이 없는 논문도 수집한다. 교수 명단/사진/Bio/기존 Research projection은 변경하지 않는다.

## Neon SQL

1. `db/migrations/009_marketing_journal_library.sql`: 저널·논문·교수 연결·수집 이력 및 검색 인덱스.
2. `db/seeds/010_marketing_journals_2022_2026.sql`: 수집 결과의 트랜잭션 upsert.

기존 프로젝트의 `quant_mkt.faculty` 테이블이 있어야 한다. 실행 순서는 스키마 → 적재다. 연결 문자열을 인자로 노출하지 않는 기존 도구를 사용할 수 있다.

```sh
python3 scripts/neon_db.py db/migrations/009_marketing_journal_library.sql
python3 scripts/neon_db.py db/seeds/010_marketing_journals_2022_2026.sql
```

SQL 적재는 같은 ID를 upsert하고, 이번 파일에 있는 논문의 교수 연결만 교체한다. 기존 다른 기간 논문을 삭제하지 않는다. 모든 저널의 API 조회가 완료되지 않으면 exporter는 SQL 생성을 거부한다.

이번 작업에서는 스키마와 적재 SQL을 실제 Neon 트랜잭션 안에서 두 번 실행해 검증한 뒤 **ROLLBACK**했다. 영구 DB 반영은 하지 않았다. SQL에는 키나 연결 문자열이 없다.

## 검증 범위

Crossref 3개 날짜 필터와 OpenAlex 저널 조회의 API 보고 건수/실제 수신 건수를 비교했고, 중복 DOI/논문 ID를 검사했다. API 내 전체 페이지 수집 검증이며, 출판사 전체 목차와 대조한 완전성 보증은 아니다. 누락 초록/키워드는 생성해 채우지 않는다. 권·호 누락은 선게재 또는 메타데이터 미제공 가능성이 있어 별도로 표시한다.

저널 수집 스크립트는 이번에 수동 실행했다. 기존 교수별 월간 GitHub Actions에 저널 수집을 연결한 것은 아니다.

## Faculty / Research 프론트엔드

사용자가 SQL을 적재한 후 Neon을 읽기 전용으로 확인했다: 6개 저널, 전체 1,843건, 연구 1,631건, 연구 중 교수 연결 515건, 끊어진 교수 연결 0건.

- 상단 `Faculty / Research`. Faculty 안에 `By University / By Name · Keyword`를 둔다.
- `/research` 첫 화면은 대학 선택 화면과 같은 6개 저널 박스다. 저널을 누르면 해당 저널의 전체 기간으로 진입하며, 전체 저널 보기도 제공한다.
- `/api/research/options`: 저널·연월·전체 연구 건수.
- `/api/research`: 연도·월·저널 AND 필터, 제목/초록 전문 검색과 키워드/저자 텍스트 검색, 20건 단위 페이지 조회.
- 편집·공지 등 `is_research=false` 레코드는 검색 결과에서 제외한다.
- 논문 제목은 원문으로 연결한다. 초록 펼치기, 개별 논문 키워드, 기존 Faculty에 연결된 교수 카드를 제공한다.
- 교수 카드 → 기존 `/faculty/{id}` 상세. 목록 복귀 시 Research로 돌아간다.
- 사용자의 초기화 설정에 따라 화면 전환/새로고침 시 필터를 저장·복원하지 않는다. Research를 다시 열면 저널 선택 화면으로 초기화한다.

이번 프론트엔드 연결 작업은 DB를 조회하며 추가 수집/LLM 호출/데이터 변경은 하지 않는다. 월별 저널 workflow와 실행 코드는 GITHUB_ACTIONS.md를 따른다. 사용자 요청으로 GitHub 연결·활성화는 나중에 진행한다.


## 로딩 시 가로 폭 고정

`main-content`는 flex 컨테이너다. Research의 자식 컨테이너에 최대 폭과 auto margin만 있으면 로딩 문구 길이로 폭이 줄었다가 카드/논문 데이터가 들어올 때 넓어진다. `.research-browser,.faculty-page`에 `width:100%;min-width:0`을 지정하고 문서의 스크롤바 공간을 안정적으로 확보했다. 지연 응답을 주입한 브라우저 테스트로 저널 로딩·논문 로딩 전후 x 좌표와 폭이 유지되는지 확인한다.

## OpenAlex 키워드 필터

Research의 전체 저널·개별 저널 목록에서 검색형 Keyword 드롭다운을 제공한다. 별도 API 수집 없이 Neon의 `journal_articles.keywords`를 사용한다.

- `/api/research?keyword=https://openalex.org/keywords/...`를 반복 지정해 여러 키워드를 OR로 선택한다(최대 30개). 저널·연도·월·검색어와는 AND로 결합한다.
- 키워드 이름 텍스트 검색과 달리 OpenAlex keyword ID가 정확히 일치하는 논문만 필터링한다. 논문 옆 키워드도 같은 필터를 추가한다.
- 응답의 `keywords`는 선택한 저널·기간·검색어 범위에서 ID별 고유 논문 수를 집계한 후보 목록이다. 키워드 선택 자체는 후보 집계에 적용하지 않아 OR 선택 시 다른 후보를 계속 고를 수 있다.
- 후보는 빈도순으로 정렬하고, 드롭다운에서 검색 후 최대 100개를 표시한다. 선택 칩 해제, Reset filters, 저널 진입·새로고침 초기화를 제공한다.
- 키워드가 없는 논문도 기본 목록에 포함하며 키워드 선택 시에만 제외한다. DB 스키마 변경이나 외부 AI 호출은 없다.

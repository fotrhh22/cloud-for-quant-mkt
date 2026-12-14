# HTML 교수 프로필 수집 도구

기존 조사 자료를 보완/재현하는 수동 도구다. 현재 서비스의 연구물은 OpenAlex, Bio는 별도 Gemini 생성, 월간 갱신은 GitHub Actions를 사용한다. 이 도구는 신규 교수 자동 발견기나 전체 서비스 갱신 명령이 아니다. [현재 데이터 기준](../../docs/DATA_PIPELINES.md)과 [운영](../../docs/OPERATIONS.md)을 먼저 확인한다.

대상은 구조 분석에서 `html`로 분류한 27개 대학이다. 나머지 8개 대학, OpenAlex, AI 요약 생성, Neon 반영은 이 수집기에 포함하지 않는다. Python 표준 라이브러리만 사용한다.

```sh
# 각 대학 첫 교수 1명: 기존 구조 분석 HTML로 추출 검증
python3 scripts/collect_html_faculty.py

# 27개 대학 전체 등록 교수: 공개 HTML 요청 후 추출
python3 scripts/collect_html_faculty.py --roster --refresh

# 저장된 HTML을 최신 추출기로 다시 처리 (네트워크 요청 없음)
python3 scripts/collect_html_faculty.py --roster

# 대학 하나만 갱신
python3 scripts/collect_html_faculty.py --roster --school 25 --refresh

# 회귀 검증
PYTHONPATH=scripts python3 -m unittest faculty_html.test_extract -v
```

`schools/*.json`의 27개 설정을 공통 HTTP 수집기와 DOM 추출기가 사용한다. 임의의 URL을 실행하는 대신 검증된 교수 목록을 입력으로 사용한다. 대학별 추가 구조는 해당 설정이나 추출기의 명시적 예외로 추가한다. 사이트 구조가 달라진 교수는 검토 대상으로 남는다.

출력은 `data/collection/2026-12-11/html_collection/` 아래 `raw/`(gzip HTML + HTTP 메타데이터), `profiles/`(교수별 추출 JSON), `*_report.json`(실행 결과)으로 나뉜다. HTTP 동시 요청은 2개, 페이지당 2 MB, 요청 제한 시간은 20초다. 429/일시적 서버 오류만 최대 3회 시도한다. ETag/Last-Modified가 있으면 조건부 요청을 한다. 기존 성공 결과는 이후 오류나 신원 검증 실패로 지우지 않는다.

## 데이터 의미

- `about`: 페이지 소개 원문이다. AI 최근 연구 요약과 별개다.
- `education`: 명시된 학력 영역의 원문 블록이다. `education_mentions_in_about`에는 소개에 있는 학위 언급을 별도로 보관한다. 이 도구에서는 학위·학교·졸업연도를 정규화하지 않으며 현재 UI에 별도 학력 섹션을 제공하지 않는다.
- `research_interests` / `faculty_keywords`: 사이트의 명시된 영역을 각각 수집한다. 논문의 Keywords를 교수 전체의 키워드로 복사하지 않는다. `field_sections`에 원래 라벨을 보관한다.
- `works`: 명시된 연구물 영역의 원문 항목이다. 논문 제목이 구조적으로 명확한 경우만 `title`을 채운다. USC처럼 해당 영역에 대중 기고가 함께 있는 경우도 있으므로, 학술 논문 여부·게재 상태·연도는 정규화/검토 후 확정해야 한다.
- `title_candidates_raw`: 페이지 상단 직급 문구 후보다. 현재 소속·직급을 확정한 기존 검증 명단을 자동으로 덮어쓰지 않는다.
- `photo_urls`: 이름/확인된 프로필 이미지 위치에 대응하는 URL만 저장한다. 이미지와 CV/PDF 파일은 다운로드하지 않는다.
- `not_found_in_inspected_html`: 검사한 페이지에서 추출하지 못했다는 뜻이다. 해당 정보가 다른 페이지나 CV에도 없다는 판정은 아니다.

Purdue의 기존 학과 목록 주소는 공식 디렉터리에서 확인한 개인 프로필 URL로 수집 입력에서만 대체한다. 근거는 `profile_url_overrides.json`에 남긴다. 디렉터리 수집 재현은 `PYTHONPATH=scripts python3 -m faculty_html.resolve_purdue`로 가능하다. 원본 ROSTER/소속 검증 자료는 수정하지 않는다.

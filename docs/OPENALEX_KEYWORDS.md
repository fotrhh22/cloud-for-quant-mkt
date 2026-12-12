# OpenAlex 원래 키워드 집계

현재 방식은 공통 Topic/Method 분류와 임베딩을 사용하지 않는다. 공통 분류·임베딩 실험 실행 코드와 캐시는 삭제했다. 핵심 평가 기록만 docs/archive에 보존한다.

1. 교수별 연구물을 DOI/Work ID(기존 raw_work_ids 포함)로 중복 제거한다. 제목·교수 이름으로 연구물을 병합하지 않는다.
2. 논문별 `openalex_keywords`에서 ID와 이름이 있는 항목만 선택한다. 동일 키워드 ID는 한 논문에서 1회만 센다.
3. 교수별 키워드의 등장 논문 수를 단순 합산한다. 연도·임베딩 유사도·OpenAlex score는 가중치로 사용하지 않는다.
4. 횟수 내림차순, 동률이면 이름·ID 순으로 정렬한다. 서로 다른 ID를 이름이 비슷하다는 이유로 병합하지 않는다.

`openalex_keyword_counts.py`가 중복 제거·집계를 담당한다. `build_faculty_catalog.py`가 카탈로그를 갱신하고 `directory_projection.py`가 Neon 화면용 payload를 만든다. 원래 OpenAlex score 등 출처 메타데이터는 로컬 연구물에 보존한다.

교수별 키워드 종합은 목록·상세에서 표시하지 않는다. 집계 데이터는 검색/추천 근거로만 유지하고, 논문에는 기본 5개와 나머지 펼쳐 보기를 제공한다. 키워드를 누르면 전체 대학의 해당 키워드 교수 검색으로 이동한다. Keywords 필터는 원래 OpenAlex ID를 사용하고 여러 키워드는 OR 조건이다. 대학/직급과는 AND 조건이다. 키워드가 없으면 새로 생성하지 않는다.

```sh
python3 scripts/build_faculty_catalog.py
python3 scripts/sync_openalex_research.py --projection-only
python3 scripts/test_openalex_keyword_counts.py
npm run typecheck
npm run test:e2e
```

305/331명에서 키워드가 있고 고유 키워드 ID는 9,702개다. 연구물 포함/제외 기준은 변경하지 않았다. 추가 수집·임베딩 호출은 없다.

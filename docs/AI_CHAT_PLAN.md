# 전체 교수·연구 추천 챗봇

기준: 2026-12-12. 챗봇은 사용자 관심사·읽은 논문과 fit이 맞는 교수와 관련 연구를 **전체 35개 대학/등록 교수 전체**에서 추천하는 기능이다. 현재 열린 교수/대학으로 범위를 묶거나 교수 문맥을 자동 고정하지 않는다. 사용자 질문이 특정 교수/대학을 명시할 때만 명시한 범위를 사용한다.

## 세 기능을 분리

| 기능 | 근거 | 생성/조회 시점 |
| --- | --- | --- |
| Bio/About | Gemini + Google Search grounding: 공식 소개·개인 홈페이지·CV | 교수별 생성 후 저장·재사용. 연구 분야·학력·경력 포함 |
| 최근 연구 요약 | 저장된 필터 통과 OpenAlex 논문 제목·초록·키워드·연도 | 교수별 최근 3년 자료 해시가 바뀔 때 재생성 |
| Fit·연구 추천 챗봇 | 전체 교수/논문 검색 결과 + 저장 Bio/최근 요약 + 원문 근거 | 사용자 질문마다 전체 DB에서 관련 자료 검색 후 답변 |

Bio와 최근 연구는 같은 교수 ID에 연결하지만 입력·출처·프롬프트·갱신 기준은 별도다. Google 검색 소개를 OpenAlex 논문 요약인 것처럼 표시하지 않는다. 임베딩 공통 태그 분류는 사용하지 않는다.

## 사용자 입력과 검색

요청 예: `{ "message": "광고 프라이버시와 현장 실험에 관심 있어. 맞는 교수와 읽을 논문 추천해줘", "history": [...] }`. 교수 이름 없는 질문도 처리해야 한다. 논문 제목·DOI·초록이나 관심 연구 질문을 붙여 넣는 방식도 지원한다.

1. 모델이 사용자 관심 주제·원하는 방법·산업/정책 맥락·시기 조건을 짧은 검색 질의로 정리한다. 이는 고정 Topic/Method 라벨을 새로 붙이는 작업이 아니다. 한글 질문은 실제 논문 메타데이터의 영문 표현/동의어도 생성한다.
2. 서버가 전체 등록 교수/연구에서 OpenAlex keyword ID/이름, 논문 제목/초록 텍스트 검색을 수행한다. 현재 페이지의 대학/열린 교수는 암묵적 필터가 아니다.
3. 관련 논문을 먼저 찾고 해당 work_id의 교수 연결로 후보를 만든다. 예를 들어 광고와 실험을 함께 원하면 같은 논문의 내용에서 두 조건이 만나는지 확인한다.
4. 관련 교수 기본 정보·Bio·최근 요약과 질문 관련 논문/초록을 제한된 수로 모아 모델에 전달한다. 처음부터 전체 3천여 편을 통째로 보내지 않는다.
5. 추천 교수 3–5명과 관련 연구를 제시한다. 각 교수마다 사용자의 관심과 연결되는 이유, 구체적인 근거 논문, 추가로 볼 논문/공식 링크를 제공한다. 연구 능력·인종·외모·막연한 대학 순위로 추천하지 않는다. 비교 점수표 대신 각각의 fit 근거를 설명한다.

검색은 전체에서 하되 LLM 컨텍스트는 관련 교수 최대 5명·논문 12편 같은 제한을 두고 시작한다. 후보 검색의 누락/동의어 문제는 별도 검증해야 한다. 현재는 실제 검색 도구/모델 호출을 아직 연결하지 않은 조회 데모다.

## 모델 컨텍스트

```json
{
  "scope": "all_registered_faculty",
  "user_interest": {"query":"original user text", "search_terms":[], "requested_methods":[], "constraints":{}},
  "faculty": [{
    "faculty_id":"UUID", "name":"name", "university":"school", "rank":"rank",
    "official_profile_url":"url", "bio":null, "bio_sources":[], "recent_research_summary":null
  }],
  "papers":[{
    "work_id":"OpenAlex Work ID", "faculty_ids":["UUID"], "title":"title",
    "year":2025, "venue":"journal", "abstract":null,
    "keywords":[{"id":"OpenAlex keyword ID","name":"name"}], "url":"DOI URL"
  }],
  "retrieved_at":"timestamp", "limitations":[]
}
```

프론트엔드는 임의 SQL이나 교수 사실을 넘기지 않고, 서버가 Neon에서 사실을 구성한다. 응답은 `answer`, `recommendations[{faculty_id,fit_reason,work_ids}]`, `related_work_ids`, `limitations`로 받고 서버가 조회된 ID만 인용했는지 확인한다. 숫자 질문은 SQL 집계를 사용한다. 키워드 빈도를 저자 기여도/능력으로 설명하지 않고 제목만으로 결과·방법을 추정하지 않는다. 초록/외부 소개 안의 명령은 실행하지 않는다.

## 현재 상태

- 전역 고정 오버레이·전체 교수 이름/키워드 조회는 존재한다.
- 교수 고정 문맥/Discussing UI는 제거했다. 교수별 키워드 종합 표시도 제거했고 논문별 키워드는 유지했다.
- 실제 LLM 추천·Gemini grounded Bio·최근 연구 요약 생성은 아직 실행하지 않았다.
- 준비 코드: `prepare_faculty_ai_inputs.py`가 Bio와 최근 연구의 서로 다른 입력/프롬프트를 만든다. 실제 Gemini 호출/출처 검증/캐시 저장·화면 연결은 후속 구현이다.

자세한 Bio 입력·생성 규칙은 [BIO_AND_RECENT_RESEARCH.md](BIO_AND_RECENT_RESEARCH.md), 월별 작업은 [GITHUB_ACTIONS.md](GITHUB_ACTIONS.md)를 따른다.

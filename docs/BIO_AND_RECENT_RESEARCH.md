# Bio/About와 최근 연구 요약 분리

## Bio: Google 검색 근거

교수마다 이름 + 구체적인 대학/경영대학 + bio/education/career로 검색한다. 약칭만으로 검색하지 않도록 대학명도 함께 넣고, HBS는 Harvard Business School로 확장한다.

예시:
- `Anita Elberse Harvard Business School bio`
- `Anita Elberse Harvard Business School education career`
- 입력에 확보된 공식 교수 프로필 URL과 검증된 개인 홈페이지 URL도 함께 제공한다.

Gemini API의 Google Search grounding을 활성화해 검색·요약·출처를 한 호출에서 수행하도록 요청할 수 있다. Google 검색 화면의 AI Overview를 긁거나 그 텍스트를 공식 소개로 저장하는 방식이 아니다. 모델이 실제 grounded 응답을 반환했는지, 문장별 인용·출처 URL이 있는지 검사한다. Google이 반환하는 citation/search attribution 메타데이터와 표시 요구사항도 함께 보존한다.

출력 예:

```json
{
  "faculty_id":"UUID",
  "bio":"분야·학력·주요 경력을 자연스럽게 연결한 한국어 인물 소개",
  "research_areas":[],
  "education":[{"degree":null,"institution":"school","field":null,"year":null,"source_url":"url"}],
  "career":[{"position":"position","institution":"school","start_year":null,"end_year":null,"source_url":"url"}],
  "citations":[{"url":"url","title":"source","claim":"supported claim"}],
  "limitations":[],
  "generated_at":"timestamp", "model":"actual model", "prompt_version":"bio-v1"
}
```

분야·학력·경력은 확인되는 내용만 포함한다. 모르는 연도/학위는 null로 두고 출처가 오래됐을 때 현재 소속으로 추정하지 않는다. 현재 DB 소속과 검색 결과가 충돌하면 검토 대상으로 남긴다. 학력은 Bio에 포함할 수 있지만 폐기했던 CV Education 추출 파이프라인이나 별도 학력 UI를 복원하지 않는다.

단순 검색 응답을 다시 별도 LLM에 요약시키는 2차 호출은 필수가 아니다. 첫 grounded 호출에 원하는 Bio 문체·필드를 지정한다. 구조화 출력과 도구의 조합 가능 여부는 실제 선택 모델/API 버전에서 확인하고, 인용을 검증하지 못하면 기존 Bio를 덮어쓰지 않는다.

## 최근 연구: OpenAlex 컨텍스트

Google 검색 내용/학력/경력은 입력하지 않는다. 교수 ID에 연결된 현재 필터 통과 연구물 중 기준일 최근 3년을 선택해 제목·초록·연도·게재처·원문 URL·원래 키워드를 준다. 최대 8편을 시작값으로 한다. 미래 발행일은 제외하고, 초록 없는 논문은 결과를 추정하지 않는다. 자료가 없으면 ‘수집된 최근 자료 부족’이라고 표시한다. ‘최근 연구를 하지 않는다’는 뜻이 아니다.

출력은 `recent_research`, `themes[{question,summary,work_ids}]`, `covered_period`, `limitations`다. 실제 최근에 다루는 연구 질문과 흐름을 설명하며 Bio와 중복시키지 않는다.

## 저장/갱신/추천 연결

Bio와 최근 요약을 faculty_id로 각각 캐시하고 source URL/work ID, 입력 해시, 모델/프롬프트 버전, 생성일을 보존한다. Bio는 프로필 변경/주기적 점검에 따라, 최근 요약은 월별 OpenAlex 갱신의 입력 해시가 바뀔 때만 다시 생성한다. 전체 교수 추천에서는 이 두 요약을 검색 보조자료로 쓰되 구체적인 fit 설명의 근거 논문을 반드시 함께 제공한다.

2026-12-12에 교수 3명 파일럿을 실제 실행했다. 기존 `OPENROUTER_API_KEY`와 `google/gemini-3.8-flash`를 사용했고, Bio 호출에 `plugins: [{"id":"web","engine":"native"}]`를 명시해 Gemini의 Google Search grounding을 실행했다. 기본 web 엔진과 구분해야 한다. Google grounding 인용 메타데이터가 없는 응답은 성공으로 처리하지 않는다. 별도의 직접 Gemini API 키는 이번 호출에 사용하지 않았다.

실제 검색 실행어는 OpenRouter 응답에 노출되지 않았다. 요청한 seed query와 실제 공개된 query를 구분해 저장한다. 최근 연구 호출에는 검색 도구와 Bio를 전혀 입력하지 않았다. 결과는 [파일럿 보고서](../data/faculty_ai_pilot/REPORT.md)에 저장했고 Neon 쓰기는 하지 않았다.

OpenRouter 공식 참고: [Web Search native engine](https://openrouter.ai/docs/guides/features/plugins/web-search).

```sh
python3 scripts/prepare_faculty_ai_inputs.py --name 'Anita Elberse' --as-of 2026-12-12
```

공식 참고: [Grounding with Google Search](https://aistudio.google.com/docs/google-search).

## 영어 생성 → 한국어 번역 직접 API 코드

현재 새 구현은 [Gemini 프로필 API](GEMINI_PROFILE_API.md)를 따른다. `scripts/generate_faculty_profiles.py`는 직접 Gemini API로 영어 Bio/최근 연구 생성 후 각각 번역하고 논문 참조를 검증한다. 위 OpenRouter 3명 호출은 이전 파일럿 기록이다. 새 구현은 아직 유료 실호출하지 않았다.

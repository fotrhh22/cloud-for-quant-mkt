# Quant Marketing Explorer

35개 대학·331개 교수 기록과 출판 연구를 Neon에서 읽는 Next.js 앱이다. University / Keyword·Name 탐색, 교수 상세, 공식 프로필·CV·개인 홈페이지 링크, 연구물·초록·키워드를 제공한다.

키워드는 원래 OpenAlex ID별 등장 논문 수의 단순 합이다. 임베딩·공통 주제/방법론 분류·별도 CV 학력 추출 UI는 사용하지 않는다. 교수별 키워드 종합은 화면에서 숨기고, 논문별 키워드만 표시한다. Research 목록은 고정 높이 상자에서 내부 스크롤한다.

AI Agent는 상단의 독립 탭과 `/agent` 페이지로 제공한다. 기본 Gemini 또는 사용자 API 키(Gemini·OpenAI·OpenRouter)로 저장된 Bio·논문·초록·키워드를 검색해 답변한다. 기본 연결은 서버의 GEMINI_API_KEY가 필요하다. 현재 화면에 범위를 묶지 않고 전체 교수 대상 관심사 fit·관련 연구 추천을 목표로 한다. Bio는 Google 검색 grounding, 최근 연구 요약은 OpenAlex 자료로 분리한다.

```sh
npm install
npm run dev
npm run typecheck
npm run build
npm run test:e2e
python3 scripts/test_openalex_keyword_counts.py
python3 scripts/test_openalex_research.py
python3 scripts/test_text_research_filter.py
```

앱은 서버 전용 DATABASE_URL을 사용한다. 로컬 비밀 키는 .env/.env.local에 두고 NEXT_PUBLIC_로 노출하지 않는다. E2E는 설치된 Chrome을 사용한다.

- [현재 계획](docs/PROJECT_PLAN.md)
- [원래 키워드 집계](docs/OPENALEX_KEYWORDS.md)
- [전체 교수·연구 추천 AI chat](docs/AI_CHAT_PLAN.md)
- [월별 GitHub Actions](docs/GITHUB_ACTIONS.md)
- [Bio와 최근 연구 요약](docs/BIO_AND_RECENT_RESEARCH.md)
- [주기적 갱신·신규 임용 대응](docs/SERVICE_MAINTENANCE.md)
- [삭제 내역](docs/CLEANUP.json)

연구 재수집은 실제 API/DB 작업이며 이번 UI 정리와 별개다. 정기 배치와 스케줄 상태는 운영 문서를 확인한다. 사진·CV 텍스트·OpenAlex 원문 근거·이미지·자격 증명은 코드 정리에서 삭제하지 않았다.

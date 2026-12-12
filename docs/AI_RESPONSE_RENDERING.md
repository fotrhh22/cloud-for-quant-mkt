# AI 응답 렌더링 범위와 개발 방안

조사일: 2026-12-12. 대상: Gemini, OpenAI, Claude API.

## 제공업체별 확인

| 제공업체 | 공식 문서에서 확인한 사항 | 프론트엔드에 주는 의미 |
|---|---|---|
| Gemini | 응답을 표·목록 등으로 작성하도록 프롬프트에서 지시 가능 | 응답 텍스트의 Markdown을 공통 렌더러로 처리 |
| OpenAI | API가 코드·수식·자연어 등 다양한 텍스트를 생성하고 output_text로 제공 | API가 웹 UI를 렌더링하는 것이 아니므로 앱의 파서와 스타일 필요 |
| Claude | 프롬프트로 Markdown 사용량과 출력 형식 제어 가능 | 도구/판단은 모델에 맡기고 표시 형식만 공통 규칙으로 안내 |

제공업체나 모델 이름이 GFM·수식·HTML 전체 지원을 보장하는 것은 아니다. 앱에서 지원할 문법을 정하고, 그 범위의 Markdown을 생성하도록 모든 모델에 동일하게 안내한다. 모델이 Markdown을 생성할 수 있다는 것과 앱이 해당 문법을 렌더링한다는 것은 별개다.

공식 근거:
- [Gemini 응답 형식 안내](https://aistudio.google.com/docs/prompting-strategies#response-format)
- [OpenAI 텍스트 생성](https://developers.openai.com/api/docs/guides/text)
- [Claude 출력 형식 제어](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

## 공통 지원 범위

| 기능 | 권장 | 구현 상태 / 방안 |
|---|---|---|
| 문단·제목·굵게·기울임·목록·인용·구분선 | 필수 | react-markdown 기본 렌더링. 제목 크기와 문단 간격을 채팅용으로 제한 |
| 인라인 코드·코드 블록 | 필수 | 현재 기본 코드 스타일·가로 스크롤 지원. 문법 강조·복사는 필요 시 추가 |
| GFM 표·취소선 | 필수 | remark-gfm 추가. 표는 셀 경계·헤더 배경과 독립 가로 스크롤 적용 |
| 긴 교수/논문 추천 | 기본 출력은 번호 목록 | 교수·소속·논문·관련성을 한 항목에 묶고 긴 문단을 표 셀에 넣지 않도록 권장 |
| 논문 근거 링크 | 필수 | 현재 서버 검증 출처 목록 유지. 이후 [P1] 인용을 검증된 출처로 직접 연결 가능 |
| 수식 | 다음 단계 권장 | remark-math + rehype-katex. 공통 출력은 $…$ / $$…$$로 안내. \\(…\\)·\\[…\\] 호환이 필요하면 코드 블록 바깥에서만 정규화. 현재 미구현 |
| 체크리스트·각주 | 선택 | 연구 추천의 우선 기능은 아님. 지원 시 체크박스는 읽기 전용, 각주 이동은 앱 내부 anchor만 사용 |
| HTML·MDX·임의 iframe·실행형 다이어그램 | 기본 제외 | raw HTML 실행 없이 표시. Mermaid 등은 실제 요구가 생기면 별도 제한된 컴포넌트로 처리 |
| 외부 이미지·모델이 만든 URL | 자동 표시 제외 | 현재 검증된 출처 링크를 사용. 텍스트에서 임의 외부 리소스를 로드하지 않음 |

사용자가 붙여 넣은 역슬래시·파이프를 전역 치환하지 않는다. 올바른 이스케이프와 코드 예제를 훼손할 수 있다. 정상적인 GFM 표는 파서가 처리한다. 스트리밍 중 아직 닫히지 않은 굵게·코드·표 구문이 있어도 렌더러가 오류 없이 갱신돼야 한다.

## 적용 순서

1. 표 렌더링과 모바일 overflow 개선, 긴 추천은 번호 목록으로 권장. 현재 변경에 포함.
2. 수식·검증된 인용 직접 연결·코드 복사. 별도 후속 작업.
3. 세 제공업체에서 같은 Markdown 샘플로 제목·중첩 목록·표·인용·코드·수식·미완성 스트림을 회귀 검증. 공급업체별 CSS를 만들지 않음.

검증은 렌더링 결과의 strong/table/thead/th/td와 raw HTML 차단을 확인하고, 실제 서비스 화면 확인은 별도 사용자 요청에 따른다.

라이브러리 근거:
- [react-markdown](https://github.com/remarkjs/react-markdown)
- [remark-gfm](https://github.com/remarkjs/remark-gfm)

## 제공된 생성형 AI 추천 답변의 간단한 평가

- 이전보다 교수 연결과 직접/인접 연구 구분이 개선됐다. 저장된 교수·연구 자료와 대조했으며 논문 전문 검증은 아니다.
- 본문에 나온 소속은 현재 명단과 일치한다. Yale의 Lan Luo는 공식 이름이 Lan E. Luo이며 USC의 동명이인과 다른 사람이다. 해당 headshot 연구의 저자는 Yale의 Lan E. Luo와 Columbia의 Olivier Toubia가 맞다. [Yale 공식 프로필](https://som.yale.edu/faculty-research/faculty-directory/lan-e-luo), [USC의 다른 Lan Luo](https://www.marshall.usc.edu/personnel/lan-luo)
- AI in Disguise의 저장 초록은 AI 이미지의 평균 CTR 열세가 통계적으로 검출되지 않았다는 취지다. 이를 평균 차이가 없다고 단정하면 원문보다 강하다.
- headshot 연구와 BRIDGE는 AI를 자극물 생성·연구 방법으로 활용한 측면이 크다. 생성형 AI 자체가 소비자 판단에 미치는 직접 효과와 동일시하지 않는 것이 좋다.
- Tianxin Zou 연구는 콘텐츠 시장의 후생·경쟁 이론에 관한 것으로, 직접 의사결정 연구와 분리하는 편이 더 명확하다.
- BRIDGE의 참가자 약 1,000명·약 5만 제품 설명, GenAI 판매 생산성 연구의 최대 16.3%와 전환율 설명은 저장 초록과 부합한다.
- P2·P5·P6·P10·P14는 붙여 넣은 답변에 정확한 원제·DOI가 없어 해당 출력만으로 저자 매칭 누락 여부를 확정하지 않는다. 미연결을 명단 부재로 단정하지 않은 표현은 적절하다.

학술 자료 근거: 현재 data/faculty_catalog.json에 저장된 해당 논문의 초록과 교수 소속. OpenAlex 수집·저자 매칭 오류까지 독립적으로 재검증한 평가는 아니다.

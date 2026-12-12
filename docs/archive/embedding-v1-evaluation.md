> Historical findings only. Experiment code and vector cache were removed after switching to raw OpenAlex keyword counts.

# 100편 실제 임베딩 결과 평가

분류 커버리지는 정확도가 아니다. 기존 고정 분류에 대한 초기 임계값은 검증 전 값이며 100편 전체에 대한 정답 태그는 아직 작성하지 않았다. 원문 API 재수집 없이 저장된 제목·초록을 사용했다.

- Topic 분류: 54/100편
- Method 분류: 27/100편
- OpenRouter 실제 입력 토큰: 16673
- 표시 단가 기반 임베딩 예상 사용료: $0.00216749 (충전 수수료 등 제외)

## 표본 내용 검토에서 드러난 누락

| 논문 | 예상했으나 선택되지 않은 태그 |
| --- | --- |
| Demand Estimation with Text and Image Data | text-image-multimodal, machine-learning |
| The cost of banning TikTok: Implications for the digital advertising market | competition-market-structure, causal-inference |
| Detecting fake-review buyers using network structure: Direct evidence from Amazon | machine-learning |
| Preferences for Firearms | public-policy-welfare |

## 판단

광고·개인정보·수요·리뷰 같은 선명한 주제의 매칭은 작동했다. 하지만 Method에서는 초록 전체의 주제 신호가 방법론을 가리고, 방법 키워드가 없는 경우 키워드 보조 점수가 결과를 낮춘다. 또한 최고점 근처 태그만 선택하는 상대 기준이 서로 다른 실제 방법의 동시 부여를 막는 사례가 있다. 예를 들어 텍스트·이미지 수요 추정 논문은 Text/Image 0.391인데 Choice Models 0.490과의 상대 기준 때문에 미선택됐다. 틱톡 논문의 DiD, 가짜 리뷰 논문의 군집분석도 놓쳤다.

따라서 현재 설정을 전체 연구에 확정 적용하지 않는다. 다음 개선은 Method에 한해 제목·초록 전체 외에 방법을 설명하는 문장/구간을 별도로 임베딩해 비교하고, 태그별 기준을 검증 표본에서 조정하는 것이다. 키워드가 해당 태그와 무관할 때에는 보조 신호가 본문 점수를 깎지 않도록 결합 방식도 비교할 필요가 있다. 전체 100편을 같은 데이터로 계속 튜닝하고 정확도를 발표하지 말고 별도 검증 표본을 유지한다.

교수 태그는 100편 안의 연구만 집계했다. recency_comparison.json에서 가중치 적용 전후 점수와 근거 수를 볼 수 있다. 3년 반감기는 유지하며 날짜는 논문 출판일을 사용한다.

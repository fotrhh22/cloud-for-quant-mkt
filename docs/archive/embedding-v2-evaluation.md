> Historical findings only. Experiment code and vector cache were removed after switching to raw OpenAlex keyword counts.

# 100편 재검증 평가 — v2

기존 벡터 688개를 캐시에서 읽었으며 API 0회·추가 비용 $0. 같은 100편과 공통 설명문을 유지했다. 운영 DB·기존 v1 결과는 변경하지 않았다.

## 수정 내용

1. 축 최고점과의 상대 점수 제한 제거.
2. 30개 태그별 임계값을 설정. broad/혼동 태그는 높은 기준, 초기 점수가 약한 태그는 낮은 탐색 기준. 아직 보정된 최적 기준이 아니다.
3. 결합을 `paper + 0.2 * max(0, keyword - paper)`로 변경. 무관한 키워드가 논문 점수를 깎지 않는다. 제목만 있는 경우 +0.03 기준은 유지.

## 결과

| 항목 | v1 | v2 |
| --- | ---: | ---: |
| Keyword 분류 논문 | 54/100 | 72/100 |
| Method 분류 논문 | 27/100 | 44/100 |
| Keyword 태그 연결 | 76 | 148 |
| Method 태그 연결 | 38 | 83 |

59편에서 태그가 바뀌었다. Keyword는 72개 추가·삭제 0개, Method는 51개 추가·6개 삭제. Method는 새로 18편이 분류되고 1편이 모든 Method를 잃어 순증 17편이다.

## 오분류·과잉 분류 검토

변경된 고위험 사례 18편을 제목·초록·키워드로 검토했다. 별도로 bandit 방법 태그 삭제도 확인했다. 100편 전체의 완전한 정답셋을 만든 것은 아니므로 전체 정확도/정밀도로 환산하지 않는다.

| 논문 | 검토 결과 |
| --- | --- |
| Demand Estimation with Text and Image Data | Text/Image·ML은 초록의 pretrained deep learning·textual/image embeddings로 뒷받침된다. Causal Inference는 일반 수요/반사실 예측 유사성으로 추가됐으나 인과 식별 방법의 근거는 부족하다. |
| Detecting fake-review buyers using network structure: Direct evidence from Amazon | unsupervised clustering으로 ML 복원은 타당하다. Social Influence는 탐지용 그래프 구조를 사회적 영향 연구로 넓힌 것이어서 현재 분류 정의와 충돌할 수 있다. |
| Extracting multistage screening rules from online dating activity data | 관측된 데이팅 활동자료로 선택 모형을 추정한다. Experiments·Game Theory·Optimization·Causal Inference는 제목·초록·키워드에서 실제 사용 근거를 확인하지 못했다. |
| Eliminating unintended bias in personalized policies using bias-eliminating adapted trees (BEAT) | 개인화/공정성과 online experiment는 확인된다. 추가된 Causal Inference는 별도 관측자료 인과 방법을 입증하지 않는다. |
| Personality pairing improves human–AI collaboration | AI를 실험 대상으로 사용한다. Machine Learning을 분석 방법으로 사용했다는 근거는 부족하다. |
| Reducing Interference Bias in Online Marketplace Experiments Using Cluster Randomization: Evidence from a Pricing Meta-experiment on Airbnb | Digital Platforms와 간섭을 고려한 실험/인과 추정 연결은 타당하다. cluster randomization을 ML 군집분석으로 읽는 것은 부적절하다. AI 주제도 명시되지 않는다. |
| Frontiers: The Intended and Unintended Consequences of Privacy Regulation for Consumer Marketing | 디지털 개인정보 규제의 마케팅·경제학 문헌 논의다. Healthcare 태그는 제공된 입력으로 뒷받침되지 않는 잘못된 주제 매핑이다. |
| Machine Learning Instrument Variables for Causal Inference | 제목·초록·키워드가 명시한 ML 복원은 타당하다. 실제 실험을 수행했다는 근거 없이 Experiments까지 붙었다. |
| Consumer Inferences from Product Rankings: The Role of Beliefs in Search Behavior | incentivized experiments가 명시되어 Experiments 복원은 타당하다. 소비자 후생·순위 추천·온라인 시장 주제도 입력에서 확인된다. |
| Managing the responsiveness of repeat customers to retail promotions: effects of ambiguous changes to the store environment | 초록이 two online experiments와 field experiment를 명시한다. Retail 및 Experiments 복원은 타당하다. |
| EXPRESS: Ratings-Informed Probit for Predicting Cannibalization | 신제품 cannibalization 주제는 타당하다. Choice/Probit 모형에서 Causal Inference·ML까지 확장할 근거는 부족하다. choice tasks가 Experiments 범위인지 별도 기준이 필요하다. |
| From Data to Decisions: Marketing Analytics, Mental Performance, and Firm Growth in an Emerging Market | 기업가 인지·기업 매출/이익 연구인데 Healthcare가 붙었다. AI/ML·개인화도 이 입력에서 명시되지 않는다. Experiments는 원래부터 타당하다. |
| A reporting checklist for large language models in behavioural science | 초록 없는 LLM 보고 체크리스트다. 이를 실제 ML 사용 논문으로 확정하기에는 제목·키워드만으로 부족하다. |
| On the friendship paradox and inversity: A network property with applications to privacy-sensitive network interventions | 네트워크 성질의 수학적 증명 및 개입 전략 연구다. 추가된 Causal Inference는 제공된 입력에서 인과 식별/효과 추정 방법을 확인할 수 없다. |
| Urban Markets in Industrializing Countries: The Sao Paulo Experience | 도시 소비자의 쇼핑·소비 패턴 연구에 Healthcare가 붙었다. Retail은 타당하다. |
| Consumer Protection: More Information or More Regulation? | 소비자 보호법 지식 연구다. 문헌 예시에 nutrition labeling이 나오지만 Healthcare가 주된 주제라는 근거는 없다. |
| Network Effects and Personal Influences: The Diffusion of an Online Social Network | 기술 채택·확산 주제는 타당하다. 예측하는 이항 선택 모형이라는 사실만으로 ML 방법을 확정하기는 어렵다. |
| Research-Driven Apps: The Last Mile of Marketing Scholarship | 마케팅 연구의 실무 전달에 관한 special-issue 논의다. Healthcare는 근거 없으며, 연구 방법 나열을 해당 글이 수행한 ML/실험으로 오인했다. |

### 기존의 타당한 태그가 사라진 사례

Pricing with bandits in the long tail: The role of competitive monitoring: Optimization 점수 0.396가 새 기준 0.42000000000000004보다 낮아 삭제됐다. 제목의 bandits가 우리 방법 정의에 직접 해당하므로 잘못된 삭제다.

## 결론

분류율은 개선됐지만 정밀도 개선으로 해석할 수 없다. 의료와 무관한 논문의 Healthcare, 관측 선택 모형의 Experiments, 연구 대상 AI와 사용 방법 ML 혼동이 발생했다. 특히 틱톡 논문의 실제 DiD는 여전히 Causal Inference 기준을 못 넘는 반면, 데이팅 관측자료에는 같은 태그가 붙었다. 전역/태그별 임계값 완화만으로 Method를 안정적으로 구분하기 어렵다.

v2는 비교 실험 결과로 보존하고 전체·Neon 확정 적용은 하지 않는다. 다음 개선은 허용된 별도 단계에서 방법을 설명하는 문장/구간을 임베딩하고, 해당 태그의 양성/음성 기준 사례를 마련해 독립 검증하는 것이다. 공통 분류 30개나 논문 포함 필터는 이번에 변경하지 않았다.

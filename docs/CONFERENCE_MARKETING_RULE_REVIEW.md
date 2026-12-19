# ICML·NeurIPS 마케팅 필터 규칙 검토

## 결론

**Source ID를 이용한 학회 제한은 유지하되, 현재 관련성 판정 규칙은 자동 게시에 사용하기 전에 수정해야 한다.** 실제 관련 연구를 놓치는 사례와 비마케팅 연구를 통과시키는 사례가 모두 확인됐다. 이전의 180건/169건은 판정 코드의 분기 통계이며, 검증된 연구 분야 분류가 아니다.

현재 저장된 614개 Work ID와 실행 코드를 대상으로 검토했다. 추가 API·AI 호출, Neon 쓰기, 원래 분류 결과 변경은 없었다. 전체 판정 사유를 집계하고, 아래 실제 사례 9개 및 합성 입력 5개로 규칙의 문제를 재현했다. 전 논문에 독립적인 정답 라벨을 붙인 검증은 아니므로 정확도·정밀도·재현율은 산출하지 않았다.

기존 결과: 포함 349, 제외 224, 보류 41. 이 숫자는 수정 후 결과가 아니다.

## 확인한 문제

| 우선순위 | 문제 | 실제 근거 | 수정 방향 |
| --- | --- | --- | --- |
| 높음 | 조회용 키워드 이름 정규식이 핵심 개념을 누락 | 기존 자료의 demand estimation, discrete choice models, sponsored search 등 12개 ID 사례가 조회 목록에서 빠짐 | 기존에 확보된 해당 ID를 조회 목록에 보완하고, 후보 조회 목록과 최종 통과 규칙을 분리 |
| 높음 | 제목의 추천·경매 표현만으로 자동 통과 | 로봇 협업을 위한 경매 메커니즘 논문이 포함됨 | 제목 표현에 더해 해당 키워드·시장/사용자 맥락을 함께 확인. 로봇·컴퓨팅 자원에 대한 비유적 경매는 별도 검토 |
| 높음 | 핵심 분야 표현이 지나치게 좁음 | assortment optimization, customer choice, reserve pricing, market equilibrium, pacing이 누락·과소인식됨 | 상품 구성·고객 선택·수요·리저브 가격·광고 페이싱·거래 시장 개념과 표현 변형을 보완 |
| 높음 | including/e.g./such as가 있는 문장 전체를 버림 | Real-Time Bidding은 쿠키·클릭의 예시 때문에 광고 연구 근거까지 버려짐 | 예시 표현을 일괄 거부 조건으로 사용하지 말고, 주된 연구 대상·실제 적용 근거와 예시만 나열한 경우를 구별 |
| 높음 | 분류 라벨이 코드 검사 순서에 따라 달라짐 | '인접' 169건 중 23건의 초록에 기존 직접 마케팅 정규식도 일치 | 관련성 판정을 먼저 수행하고, 설명용 주제와 근거는 독립적으로 중복 저장 |
| 보통 | 문장 분리가 약어에 취약 | 같은 예시가 such as이면 보류, e.g.이면 포함되는 합성 사례 재현 | 약어를 처리하는 문장 분리와 예시 구문 처리를 일관되게 적용 |
| 보통 | URL도 본문으로 정규화해 매칭 | 플랫폼 연구 한 건의 유일한 기록 근거가 GitHub URL의 two-sided-market 부분 | URL·이메일·코드 저장소 주소를 제거한 텍스트에서 근거 추출 |
| 보통 | 중복 제거가 Work ID 기준에 그침 | 동일 정규화 제목·연도의 3쌍이 별도 ID로 존재 | DOI·확인된 버전 연결로 병합하고, 같은 제목만으로 강제 병합하지 않고 의심 그룹 보존 |

**12개 키워드 사례는 12편의 누락 논문이라는 뜻이 아니다.** 새 ID를 보완했을 때 추가로 잡히는 논문 수는 별도 조회해야 알 수 있다. 사례로 확인한 누락 ID: demand-estimation, demand-learning, discrete-choice-models, choice-models, choice-modeling, sponsored-search, platform-competition, two-sided-markets, real-time-bidding, revenue-maximization, revenue-optimization, market-equilibrium.

## 실제 판정 사례

| 논문 | 현재 판정 | 확인한 내용 |
| --- | --- | --- |
| [PASTA: Pessimistic Assortment Optimization](https://proceedings.mlr.press/v202/dong23e.html) | 제외 | 상품 구성 최적화, 고객 선택, 기업 매출을 초록에서 명시. product assortment/consumer choice만 제한적으로 인식하는 현재 규칙의 누락 사례 |
| [Selling Data as a Digital Good with Scaling Valuations](https://proceedings.mlr.press/v306/li26aw.html) | 제외 | 판매자·구매자·수요·수익·데이터 시장·메커니즘 설계가 연구 대상. 경매/시장 설계를 포함한다는 현재 범위와 불일치 |
| [Predicting Choice with Set-Dependent Aggregation](https://proceedings.mlr.press/v119/rosenfeld20a.html) | 제외 | 온라인 플랫폼의 선택 예측과 행동 선택 모델, 실제 선택 데이터 평가를 다룸. 일반 choice/choice model 표현이 누락됨 |
| [Real-Time Bidding with Side Information](https://proceedings.neurips.cc/paper_files/paper/2017/hash/0bed45bd5774ffddc95ffe500024f628-Abstract.html) | 보류 | 광고 경매 입찰·광고주 클릭·예산이 직접 연구 대상. e.g.는 쿠키와 클릭의 예시인데 문장 전체가 배제됨 |
| [Revenue-Incentive Tradeoffs in Dynamic Reserve Pricing](http://proceedings.mlr.press/v139/deng21c/deng21c.pdf) | 보류 | 초록이 없고 dynamic pricing 두 단어 사이에 reserve가 있어 제목 매칭 실패. 이 보류는 연구 주제의 모호함보다 표현 누락 문제 |
| [Bootstrapping Fisher Market Equilibrium and First-Price Pacing Equilibrium](https://proceedings.mlr.press/v235/liao24b.html) | 보류 | 시장 균형·1가격 경매의 예산 관리가 연구 대상. 시장/페이싱 표현 누락과 such as 처리 때문에 보류 |
| [Auction Mechanism Design for Multi-Robot Coordination](https://proceedings.neurips.cc/paper_files/paper/2003/hash/40c48dab939a482f04dcecde07e27de6-Abstract.html) | 포함 | 초록의 응용은 로봇 견인·경로 계획·페인트볼 협업. auction design 키워드와 제목만으로 통과한 과잉 포함 사례 |
| Policy Design for Two-sided Platforms with Participation Dynamics | 포함 | 주제 자체는 관련될 수 있으나, 저장된 유일한 판정 근거는 GitHub URL. 근거 추출의 결함이며 포함 판정이 반드시 틀렸다는 의미는 아님 |
| [Autobidding Auctions with LLM-Powered Creatives](https://proceedings.mlr.press/v306/wang26kx.html) | 포함·인접 | 광고 자동 입찰 연구도 제목의 auctions 분기에서 먼저 통과하면 인접으로 분류됨. '인접'이 관련성이 낮다는 뜻이 아님 |

## 최소 수정안

1. **후보 조회:** 정확한 주 출판처 Source ID는 유지. 누락된 기존 키워드 ID를 보완하고 사용 목록을 버전으로 고정한다. 재실행 때 후보 수와 새 ID 차이를 기록한다.
2. **텍스트 정리:** URL·이메일을 제거하고 약어와 하이픈을 처리한다. 원문과 정리된 근거 구간을 함께 보존한다.
3. **관련성 확인:** 광고, 가격·수요, 상품 구성·선택, 추천, 시장 설계 각각의 명시적 표현과 문맥을 함께 검사한다. bandit/LLM/causal inference 같은 방법 이름만으로는 통과시키지 않는다.
4. **인접 용어:** auction/recommendation/mechanism design 한 단어로 즉시 통과시키지 않는다. 추천 시스템 연구는 사용자·아이템·선호·추천 성과 맥락, 경매/시장 설계는 거래·입찰·가격·판매자/구매자·광고 예산 등의 맥락과 연결한다. 로봇 제어 같은 다른 대상의 비유적 사용은 별도로 판단한다.
5. **연구 적용과 예시:** 실제 연구 대상 또는 실험·데이터 적용이면 포함 근거로 쓴다. 도입부에서 여러 잠재 응용을 나열한 것뿐이면 보류한다. including/e.g. 자체는 거부 조건이 아니다.
6. **근거 부족:** 초록이 없어도 명확한 제목과 일치하는 키워드가 있으면 판단할 수 있다. 의미가 여러 개인 키워드 하나만 있으면 보류한다. predictive churn은 고객 이탈이 아니라 모델 예측 변경을 뜻할 수도 있으므로 churn 단어만 추가해 통과시키지 않는다.
7. **출력:** 포함/제외/보류와 일치 개념·근거를 저장한다. 기존 180/169 구분은 폐기하고, 설명용 분야는 판정 순서와 무관하게 여러 개 기록한다.

이 수정안도 비AI 규칙으로 구현할 수 있지만 모든 의미를 완벽히 구분하지는 못한다. 위 실제 사례를 회귀 검증에 포함하고, 수정 전후 이동 건수와 사례를 비교한 뒤 월간 자동 게시 범위를 정하는 것이 적절하다.

## 재현

```sh
python3 scripts/review_conference_marketing_rules.py
```

결과: `data/conference_marketing_live/rule_review.json`. 원래 neurips.json/icml.json의 SHA-256을 기록하고 실행 후 동일한지 검증한다. 합성 입력은 실제 수집 논문과 구분해 저장한다. 현재 분류 코드나 614건의 판정을 수정하는 스크립트가 아니다.

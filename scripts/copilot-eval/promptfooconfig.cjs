const tests=[
 ['강화학습을 활용한 최근 연구 추천','강화학습|reinforcement|bandit'],
 ['Bradley Shapiro의 주요 연구 분야를 소개해줘','Shapiro|샤피로',false],
 ['현재 등록된 대학과 교수는 각각 몇 개, 몇 명이야?','35.*331|331.*35',false],
 ['Anna Tuchman의 최근 연구를 논문과 함께 알려줘','Tuchman|터크먼'],
 ['Anita Elberse의 소속과 연구 분야는?','Harvard|하버드',false],
 ['최근 3년간 생성형 AI와 소비자 의사결정을 다룬 논문과 연결된 교수들을 알려줘','생성형|generative|GenAI'],
 ['디지털 광고 효과를 인과적으로 측정한 교수와 논문 추천해줘','광고|advertising'],
 ['현장 실험이나 자연실험으로 플랫폼의 영향을 분석한 논문을 추천해줘','실험|experiment'],
 ['개인정보 보호와 광고 타기팅 관련 연구를 찾아줘','개인정보|프라이버시|privacy'],
 ['구독 서비스의 고객 이탈 예측 관련 논문은?','이탈|churn'],
 ['Who studies dynamic pricing? Cite papers.','pric'],
 ['Find research on grocery shopping and depression.','depress'],
 ['Show studies on prescription drug advertising.','drug|pharma|prescription|antidepressant'],
 ['Journal of Marketing에서 2024년에 나온 브랜드 관련 논문을 알려줘','brand|브랜드'],
 ['가격 차별과 성별에 관한 Pink Tax 연구를 찾아줘','pink|성별'],
 ['미국 총기 선호를 분석한 연구와 연결된 교수는?','총기|firearm'],
 ['소비자 리뷰와 ChatGPT 관련 연구가 있을까?','리뷰|review'],
 ['LLM으로 인간 설문 응답을 모사하는 연구를 계획 중이야. 관련 교수와 근거 논문을 추천해줘','LLM|언어모델|언어 모델|설문'],
 ['재고 비축을 반영한 동적 이산선택 모형 연구를 알려줘','비축|stockpil'],
 ['TV 광고 수익성에 관한 논문과 저자를 알려줘','TV|텔레비전']
];
module.exports={prompts:['{{question}}'],providers:['file://./provider.cjs'],
 tests:tests.map(([question,pattern,cite=true])=>({vars:{question},assert:[
 {type:'javascript',value:'new RegExp('+JSON.stringify(pattern)+',"is").test(output)'},
 ...(cite?[{type:'javascript',value:'context.providerResponse.metadata.links > 0'}]:[])
 ]}))};

"""Read-only cosine search smoke test. Sends only sample questions to Workers AI."""
import json
from embed_copilot import client, query

samples = [
    '강화학습을 활용한 동적 가격 책정',
    'Dynamic pricing with reinforcement learning',
    '온라인 광고 효과를 측정하는 현장 실험',
    'Field experiments measuring online advertising effectiveness',
    '소비자의 지불 의사와 가격 민감도',
    'Consumer willingness to pay and price sensitivity',
]
if __name__ == '__main__':
    vectors, _ = client()(samples)
    for sample, vector in zip(samples, vectors):
        sql = f"""select json_build_array(title,round((1-distance)::numeric,4)) from (
          select title, embedding <=> '{json.dumps(vector)}'::vector distance
          from quant_mkt.paper_search where embedding_model='@cf/baai/bge-m3'
          and embedding is not null order by distance, paper_id limit 5) x"""
        print(json.dumps([sample,[json.loads(x) for x in query(sql).splitlines()]],ensure_ascii=False))

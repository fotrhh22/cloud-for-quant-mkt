"""Directory projection with raw OpenAlex keywords, no custom classification."""
from openalex_keyword_counts import aggregate_keywords,keyword_list,deduplicate_works

def directory_payload(record):
 result={k:v for k,v in record.items() if k not in {'education','education_status','research_works'}}
 works=deduplicate_works(record.get('research_works',[]))
 result['keywords']=aggregate_keywords(works)
 result['keyword_source']='openalex';result['keyword_aggregation']='unique_paper_count'
 result['research_works']=[{**{k:w.get(k) for k in ['id','title','year','abstract','venue','url']},'keywords':keyword_list(w)} for w in works]
 return result

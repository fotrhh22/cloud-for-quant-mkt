"""Shared text inputs and deterministic publication gate. No AI/model decisions."""
import hashlib,json

def text_abstract(work):
 if work.get('abstract'):return work['abstract']
 index=work.get('abstract_inverted_index') or {};positions={i:w for w,ps in index.items() for i in ps}
 return ' '.join(positions.get(i,'') for i in range(max(positions)+1)) if positions else None

def review_input(work):return {'id':work['id'],'doi':work.get('doi'),'title':work.get('title'),'abstract':text_abstract(work)}

def input_hash(work,version='marketing-text-v2'):
 fields=review_input(work);return hashlib.sha256(json.dumps({'title':fields['title'],'abstract':fields['abstract'],'classifier_version':version},ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def decision_for(work,version='marketing-text-v2'):
 from text_research_filter import classify,VERSION
 if version!=VERSION:raise ValueError('Unsupported publication filter version: '+version)
 return classify(work)

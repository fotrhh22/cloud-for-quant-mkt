"""Three-person pilot: Gemini native Google grounding for Bio; offline inputs for research.
No Neon writes. Never use Bio/search information in the separate research request.
"""
import argparse,concurrent.futures,hashlib,json,os,re,time,urllib.request,urllib.error
from datetime import date,datetime,timezone
from pathlib import Path
from openalex_client import ROOT
from prepare_faculty_ai_inputs import build_inputs
MODEL='google/gemini-3.8-flash';ENDPOINT='https://openrouter.ai/api/v1/chat/completions'
OUT=ROOT/'data/faculty_ai_pilot';NAMES=['Anita Elberse','Bradley Shapiro','Anna Tuchman']

def api_key():
 key=os.environ.get('OPENROUTER_API_KEY')
 if key:return key
 values={}
 for p in [ROOT/'.env',ROOT/'.env.local']:
  if p.exists():
   for line in p.read_text().splitlines():
    if line.startswith('OPENROUTER_API_KEY='):values['key']=line.split('=',1)[1].strip().strip('\"\x27')
 if not values.get('key'):raise RuntimeError('OPENROUTER_API_KEY_missing')
 return values['key']

def parse_json(text):
 s=text.strip();s=re.sub(r'^```(?:json)?\s*','',s);s=re.sub(r'\s*```$','',s)
 try:return json.loads(s)
 except json.JSONDecodeError:
  start=s.find('{');end=s.rfind('}')
  if start>=0 and end>start:return json.loads(s[start:end+1])
  raise RuntimeError('Model response is not JSON')

def request(payload):
 for attempt in range(2):
  req=urllib.request.Request(ENDPOINT,data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+api_key(),'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=150) as r:d=json.load(r)
   if d.get('error'):raise RuntimeError('Provider returned an error object')
   return d
  except urllib.error.HTTPError as e:
   if attempt or e.code not in [429,500,502,503]:raise RuntimeError(f'OpenRouter HTTP {e.code}; body omitted') from None
   time.sleep(2)
 raise RuntimeError('Request failed')

def search_metadata(data):
 found={}
 def walk(x,path=''):
  if isinstance(x,dict):
   for k,v in x.items():
    p=path+'.'+k
    if k in ['web_search_queries','webSearchQueries','search_queries','searchQueries','search_query','search_query_used','search_terms']:found[p]=v
    walk(v,p)
  elif isinstance(x,list):
   for i,v in enumerate(x):walk(v,path+f'[{i}]')
 walk(data);return found

def generate_bio(context,refresh=False):
 path=OUT/(context['faculty_id']+'-bio.json');fingerprint=hashlib.sha256(json.dumps(context,sort_keys=True).encode()).hexdigest()
 if path.exists() and not refresh:
  old=json.loads(path.read_text())
  if old.get('input_hash')==fingerprint and old.get('status')=='generated':return old
 system=context['system_prompt']+'''\nReturn ONLY a JSON object with these fields: bio (one short Korean paragraph, about 3 sentences), research_areas (array), education (array of degree/institution/field/year/source_url), career (array of position/institution/start_year/end_year/source_url), citations (array of url/title), limitations (array). No markdown fences. Dates may be null. The bio paragraph must include the main verified degrees and career, not only research areas.''' 
 payload={'model':MODEL,'messages':[{'role':'system','content':system},{'role':'user','content':'Perform Google Search now for this specific faculty member using the following seeded queries; do not answer from memory. Prioritize the official profile. Identity and queries:\n'+json.dumps({k:v for k,v in context.items() if k!='system_prompt'},ensure_ascii=False)}],'plugins':[{'id':'web','engine':'native'}],'max_tokens':3500,'temperature':0.2,'reasoning':{'effort':'low'}}
 d=request(payload);message=d['choices'][0]['message'];annotations=message.get('annotations') or [];citations=[a['url_citation'] for a in annotations if a.get('type')=='url_citation' and a.get('url_citation',{}).get('url')]
 raw=OUT/(context['faculty_id']+'-bio-response.json');raw.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
 if not citations:raise RuntimeError('Grounding citations absent; refuse to label Bio as search-grounded')
 parsed=parse_json(message.get('content') or '');assert parsed.get('bio') and isinstance(parsed.get('education'),list) and isinstance(parsed.get('career'),list)
 result={'faculty_id':context['faculty_id'],'name':context['faculty_name'],'status':'generated','purpose':'bio','provider':'OpenRouter Gemini native Google Search grounding','model':d.get('model',MODEL),'backend_provider':d.get('provider'),'input_hash':fingerprint,'seed_queries_requested':context['seed_queries'],'provider_search_queries':search_metadata(d),'provider_queries_exposed':bool(search_metadata(d)),'grounding_annotations':annotations,'grounding_citations':citations,'output':parsed,'usage':d.get('usage',{}),'generated_at':datetime.now(timezone.utc).isoformat()};path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Bio generated:',context['faculty_name'],flush=True);return result

def generate_recent(context,refresh=False):
 path=OUT/(context['faculty_id']+'-recent.json');fingerprint=hashlib.sha256(json.dumps(context,sort_keys=True).encode()).hexdigest()
 if path.exists() and not refresh:
  old=json.loads(path.read_text())
  if old.get('input_hash')==fingerprint:return old
 if not context['papers']:
  result={'faculty_id':context['faculty_id'],'name':context['faculty_name'],'status':'insufficient_data','input_hash':fingerprint,'source':'saved_filtered_openalex_only','context':context,'model_call':False,'output':{'recent_research':'현재 수집·필터링된 OpenAlex 자료에 최근 3년 논문이 없어 최근 연구 흐름을 요약할 수 없습니다. 이는 최근 연구가 없다는 의미는 아닙니다.','themes':[],'limitations':context['limitations']}}
 else:
  system=context['system_prompt']+'''\nReturn ONLY JSON: recent_research (short Korean paragraph, 3-5 sentences), themes (array of question/summary/work_ids), covered_period, limitations. Every theme needs supplied work IDs. Use only supplied data, never memory. No markdown fences.'''
  payload={'model':MODEL,'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps({k:v for k,v in context.items() if k!='system_prompt'},ensure_ascii=False)}],'max_tokens':2400,'temperature':0.2,'reasoning':{'effort':'low'}}
  # No plugins/tools/search and no Bio in this request.
  d=request(payload);(OUT/(context['faculty_id']+'-recent-response.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');parsed=parse_json(d['choices'][0]['message'].get('content') or '');allowed={w['id'] for w in context['papers']}
  for theme in parsed.get('themes',[]):
   if not theme.get('work_ids') or not set(theme['work_ids'])<=allowed:raise RuntimeError('Research summary cites unsupported work IDs')
  result={'faculty_id':context['faculty_id'],'name':context['faculty_name'],'status':'generated','source':'saved_filtered_openalex_only','model':d.get('model',MODEL),'input_hash':fingerprint,'model_call':True,'context':context,'output':parsed,'usage':d.get('usage',{})}
 path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Recent prepared:',context['faculty_name'],result['status'],flush=True);return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');args=p.parse_args();OUT.mkdir(exist_ok=True);cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());inputs=[]
 for name in NAMES:
  f=next(f for f in cat['faculty'] if f['name']==name);u=next(u for u in cat['universities'] if u['id']==f['university_id']);c=build_inputs(f,u,date(2026,12,12));inputs.append(c);(OUT/(f['id']+'-inputs.json')).write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  futures=[pool.submit(generate_bio,c['bio'],args.refresh) for c in inputs]+[pool.submit(generate_recent,c['recent_research'],args.refresh) for c in inputs]
  results=[f.result() for f in futures]
 (OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n');print('Completed',len(results),'results')
if __name__=='__main__':main()

"""Offline reverse matching from official/CV evidence to cached work authorships."""
import collections,gzip,json,re
from pathlib import Path
from collect_openalex_research import norm,doi,title_match,author_name_matches,ROOT
OUT=ROOT/'data/openalex_resolution'
def resolution_name_matches(name,byline):
 if author_name_matches(name,byline):return True
 a=norm(name).split();b=norm(byline).split();aliases={'bill':'william','srini':'sriniketh','bobby':'bo'}
 return bool(a and b and a[-1]==b[-1] and (aliases.get(a[0]) in b or any(x in b for x in a[1:-1])))
def load_evidence():
 evidence={}
 for r in json.loads((OUT/'evidence_index.json').read_text()):
  docs=[]
  for file in r['files']:
   d=json.loads((ROOT/file).read_text());text='\n'.join(p['text'] for p in d['pages']) if 'pages' in d else d.get('text','')
   text=re.sub(r'([A-Za-z])-\s*\n\s*([a-z])',r'\1\2',text)
   docs.append({'url':d.get('url'),'file':file,'text':text,'normalized':norm(text),'dois':{doi(x.strip('.,;)”')) for x in re.findall(r'10\.\d{4,9}/[^\s<>\"\x27]+',text)}})
  extra=OUT/'additional_evidence'/f"{r['faculty_id']}.json"
  if extra.exists():
   for d in json.loads(extra.read_text()):docs.append({**d,'file':str(extra.relative_to(ROOT)),'normalized':norm(d['text']),'dois':{doi(x.strip('.,;)”')) for x in re.findall(r'10\.\d{4,9}/[^\s<>\"\x27]+',d['text'])}})
  evidence[r['faculty_id']]={'name':r['name'],'docs':docs}
 return evidence

def main():
 evidence=load_evidence();works={}
 paths=list((ROOT/'data/openalex_collection/cache').glob('*.json.gz'))+list((ROOT/'data/openalex_pilot').glob('*-works.json'))+list((OUT/'work_responses').glob('*.json'))
 for p in paths:
  d=json.loads(gzip.decompress(p.read_bytes())) if p.suffix=='.gz' else json.loads(p.read_text())
  for w in d.get('results',[d]):
   if w.get('id','').startswith('https://openalex.org/W') and w.get('title'):works[w['id']]=w
 titleindex=collections.defaultdict(set);doiindex=collections.defaultdict(set)
 for wid,w in works.items():
  words=norm(w['title']).split()
  if len(words)>=4:
   width=min(5,len(words))
   for pos in {0,max(0,len(words)//2-width//2),len(words)-width}:titleindex[' '.join(words[pos:pos+width])].add(wid)
  if w.get('doi'):doiindex[doi(w['doi'])].add(wid)
 results=[]
 for fid,e in evidence.items():
  matches=[];authors=collections.defaultdict(list)
  possible=set()
  for d in e['docs']:
   words=d['normalized'].split()
   for width in [4,5]:
    for i in range(len(words)-width+1):possible.update(titleindex.get(' '.join(words[i:i+width]),()))
   for value in d['dois']:possible.update(doiindex.get(value,()))
  for wid in possible:
   w=works[wid]
   # Target byline must resemble the professor; title match then identifies its ID.
   byline=[a for a in w.get('authorships',[]) if resolution_name_matches(e['name'],(a.get('author') or {}).get('display_name') or a.get('raw_author_name',''))]
   if not byline:continue
   srcs=[{'url':d['url'],'file':d['file'],'method':'doi' if doi(w.get('doi')) and doi(w['doi']) in d['dois'] else 'title'} for d in e['docs'] if (doi(w.get('doi')) and doi(w['doi']) in d['dois']) or title_match(w['title'],d['normalized'])]
   if not srcs:continue
   m={'id':w['id'],'title':w['title'],'doi':w.get('doi'),'year':w.get('publication_year'),'evidence':srcs,'authors':[{'id':(a.get('author') or {}).get('id'),'name':(a.get('author') or {}).get('display_name'),'institutions':[i['display_name'] for i in a.get('institutions',[])]} for a in byline]};matches.append(m)
   for a in m['authors']:
    if a['id']:authors[a['id']].append(m['id'])
  results.append({'faculty_id':fid,'name':e['name'],'matched_works':matches,'author_ids':[{'id':a,'work_matches':len(set(ws))} for a,ws in sorted(authors.items(),key=lambda x:-len(set(x[1])))]})
 (OUT/'reverse_matches.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 for r in results:print(r['name'],len(r['matched_works']),r['author_ids'])
if __name__=='__main__':main()

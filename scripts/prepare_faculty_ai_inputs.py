"""Prepare separate grounded-bio and OpenAlex-research inputs. No model calls."""
import argparse,json
from datetime import date,datetime
from zoneinfo import ZoneInfo
from openalex_client import ROOT
from openalex_keyword_counts import keyword_list,deduplicate_works

BIO_PROMPT='''Write a concise Korean academic biography for this specific person using Google Search grounding. Search the seeded queries and use the official profile URL as an identity anchor. Prefer the university biography, verified personal website and official CV. Cover research areas, verified degrees and career history. Do not confuse namesakes or treat an old affiliation as current. Return a short bio, research_areas, education, career, citations and limitations. Each factual claim must link to a supporting source. Degree/field/year/appointment dates not found must be null or omitted, never guessed. Do not infer education from coauthors or institutions appearing in a paper. Do not summarize recent papers here. Include URLs and preserve grounding citations/search attribution metadata. Grounded output is generated content, not a verbatim official biography.'''
RESEARCH_PROMPT='''Summarize the supplied professor's recent research in Korean using only the supplied filtered OpenAlex papers. Explain current research questions and themes, not a generic biography. Link each theme to supplied work IDs. Use abstracts to explain findings; a title or keyword alone does not establish a result or method. Do not add biography, education, career or web-search facts. If data are sparse or abstracts absent, state the limitation. Return recent_research, themes with work_ids, covered_period and limitations.'''

def build_inputs(person,university,as_of):
 school={'HBS':'Harvard Business School','GSB':'Graduate School of Business','Booth':'Booth School of Business','Kellogg':'Kellogg School of Management'}.get(university['business_school'],university['business_school']);name=person['name']
 identity=school if university['name'].split()[0].lower() in school.lower() else university['name']+' '+school
 queries=[f'{name} {identity} bio',f'{name} {identity} education career']
 bio={'faculty_id':person['id'],'purpose':'grounded_bio','faculty_name':name,'university':university['name'],'business_school':school,'official_profile_url':person.get('official_profile_url'),'personal_website_url':(person.get('assets',{}).get('personal_website') or {}).get('url'),'seed_queries':queries,'tool':'google_search','system_prompt':BIO_PROMPT,'output_fields':['bio','research_areas','education','career','citations','limitations']}
 try:cutoff=as_of.replace(year=as_of.year-3)
 except ValueError:cutoff=as_of.replace(year=as_of.year-3,day=28)
 papers=[];future=0;missing_dates=0
 for w in deduplicate_works(person.get('research_works',[])):
  try:d=date.fromisoformat(w.get('publication_date') or f"{int(w['year'])}-07-01")
  except (ValueError,TypeError,KeyError):missing_dates+=1;continue
  if d>as_of:future+=1;continue
  if d<cutoff:continue
  papers.append({**{k:w.get(k) for k in ['id','doi','title','year','publication_date','abstract','venue','url']},'keywords':keyword_list(w)})
 papers.sort(key=lambda w:(w.get('publication_date') or '',w.get('year') or 0),reverse=True);limitations=[]
 if not papers:limitations.append('No collected publications in the selected recent period; this does not prove absence of research.')
 if any(not p.get('abstract') for p in papers[:8]):limitations.append('Some abstracts are missing; do not infer findings from titles.')
 recent={'faculty_id':person['id'],'purpose':'recent_research_only','faculty_name':name,'as_of':as_of.isoformat(),'period_start':cutoff.isoformat(),'period_end':as_of.isoformat(),'eligible_recent_paper_count':len(papers),'papers':papers[:8],'future_dated_records_excluded':future,'unknown_date_records_excluded':missing_dates,'source':'saved_filtered_openalex','google_search':False,'system_prompt':RESEARCH_PROMPT,'limitations':limitations}
 return {'bio':bio,'recent_research':recent}

def main():
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--name');g.add_argument('--faculty-id');p.add_argument('--as-of',default=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat());args=p.parse_args();cat=json.loads((ROOT/'data/faculty_catalog.json').read_text());people=[f for f in cat['faculty'] if f['id']==args.faculty_id or f['name']==args.name]
 if len(people)!=1:raise SystemExit('Specify a unique faculty ID; name is absent or ambiguous.')
 f=people[0];u=next(u for u in cat['universities'] if u['id']==f['university_id']);result=build_inputs(f,u,date.fromisoformat(args.as_of));folder=ROOT/'data/faculty_ai_inputs';folder.mkdir(exist_ok=True);path=folder/(f['id']+'.json');path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'file':str(path.relative_to(ROOT)),'seed_queries':result['bio']['seed_queries'],'recent_papers':len(result['recent_research']['papers']),'model_calls':0},ensure_ascii=False))
if __name__=='__main__':main()

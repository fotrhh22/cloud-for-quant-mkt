"""Apply reviewed, publication-backed author mappings; never trusts a whole mixed profile."""
import collections,json
from pathlib import Path
from collect_openalex_research import ROOT,venue_for,doi,abstract,norm,institution_matches
from reverse_openalex_evidence import load_evidence,resolution_name_matches
OUT=ROOT/'data/openalex_resolution';DEST=OUT/'confirmed_records';DEST.mkdir(exist_ok=True)
APPROVED={
'Bill Boulding':['A5006396006'], 'Bobby Zhou':['A5061757404'],
'Qiaochu Wang':['A5053574754'], 'Tai Lam':['A5139396065'],
'Bingqing Li':['A5106343832'], 'Rahul Suhag':['A5034451538'],
'Srini Vijayaraghavan':['A5015534341'], 'Weiqing Zhang':['A5074195428'],
'Shunyuan Zhang':['A5102749895'], 'Yi Zhu':['A5004896482'],
'Ying Xie':['A5033829087'], 'Behnam Mohammadi':['A5101184869'],
'Vineet Kumar':['A5100663903','A5107448134'],
'Jason Yujian Zhao':['A5119246503','A5101094239'],
}
REJECTED_MIXED={'Qiaochu Wang':['A5038797982'],'Weiqing Zhang':['A5101948033'],'Yi Zhu':['A5062474168'],'Peter Lee':['A5022032897']}

def main():
 policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());targets=json.loads((OUT/'targets.json').read_text());baseline=json.loads((ROOT/'data/openalex_collection/results.json').read_text());evidence=load_evidence();matches={r['name']:r for r in json.loads((OUT/'reverse_matches.json').read_text())};old={r['faculty_id']:r for r in baseline['records']};universities={u['id']:u['name'] for u in json.loads((ROOT/'data/faculty_catalog.json').read_text())['universities']};decisions=[]
 for person in targets:
  name=person['name'];fid=person['id'];match=matches[name];approved=['https://openalex.org/'+a for a in APPROVED.get(name,[])];decision={'faculty_id':fid,'name':name,'confirmed_author_ids':approved,'rejected_mixed_profile_ids':['https://openalex.org/'+a for a in REJECTED_MIXED.get(name,[])],'split_profile_confirmed':len(approved)>1,'evidence_file':'data/openalex_resolution/reverse_matches.json'}
  if not approved:
   nulls=sum(any(a['id'] is None for a in w['authors']) for w in match['matched_works']);decision.update({'status':'unresolved','reason':'matched_publications_have_unassigned_author_id' if nulls else 'matching_paper_assigned_to_mixed_author_profile' if name=='Peter Lee' else 'insufficient_primary_publication_evidence','matched_work_count':len(match['matched_works']),'null_author_work_count':nulls});decisions.append(decision);continue
  # Every approved ID needs an explicit work-title or DOI link to primary evidence.
  for aid in approved:assert any(any(a['id']==aid for a in w['authors']) for w in match['matched_works']),(name,aid,'missing reverse evidence')
  raw={};candidates=[]
  for aid in approved:
   d=json.loads((OUT/'author_works'/(aid.rsplit('/',1)[-1]+'.json')).read_text());assert d['paging']['complete'];raw.update({w['id']:w for w in d['results']});links=[w for w in match['matched_works'] if any(a['id']==aid for a in w['authors'])]
   institutions=sorted({i['display_name'] for w in d['results'] for a in w.get('authorships',[]) if a.get('author',{}).get('id')==aid for i in a.get('institutions',[])})
   byline_name=next(a['name'] for w in links for a in w['authors'] if a['id']==aid)
   candidates.append({'author_id':aid,'display_name':byline_name,'institutions':institutions,'institution_match':any(institution_matches(universities[person['university_id']],i) for i in institutions),'source_work_matches':links,'paging':d['paging']})
  matched_ids={w['id'] for w in match['matched_works']};matched_dois={doi(w['doi']) for w in match['matched_works'] if w.get('doi')};known_coauthors=set()
  for w in raw.values():
   if w['id'] in matched_ids or (doi(w.get('doi')) and doi(w['doi']) in matched_dois):known_coauthors.update(a['author'].get('id') for a in w.get('authorships',[]) if a.get('author',{}).get('id') not in approved and not resolution_name_matches(name,a.get('author',{}).get('display_name') or ''))
  known_coauthors.discard(None);published={};quarantine=[];excluded=collections.Counter()
  for w in raw.values():
   venue,reason=venue_for(w,policy)
   if not venue:excluded[reason]+=1;continue
   own=[a for a in w.get('authorships',[]) if a.get('author',{}).get('id') in approved]
   direct=w['id'] in matched_ids or bool(doi(w.get('doi')) and doi(w['doi']) in matched_dois)
   shared=any(a.get('author',{}).get('id') in known_coauthors for a in w.get('authorships',[]))
   if not own or not (direct or shared):quarantine.append({'id':w['id'],'title':w['title'],'reason':'no_confirmed_title_doi_or_coauthor_link'});continue
   key=doi(w.get('doi')) or norm(w['title'])+'|'+venue['venue_name'];authors=[{'id':a.get('author',{}).get('id'),'name':a.get('author',{}).get('display_name') or a.get('raw_author_name') or 'Unknown','position':i+1} for i,a in enumerate(w.get('authorships',[]))]
   record={'id':w['id'],'doi':doi(w.get('doi')) or None,'title':w['title'],'year':w.get('publication_year'),'publication_date':w.get('publication_date'),'type':'published','openalex_type':w['type'],'venue':venue['venue_name'],'venue_type':venue['venue_type'],'source_id':venue['source_id'],'source_name':venue['source_name'],'url':w.get('doi') or venue['landing_page_url'] or w['id'],'abstract':abstract(w.get('abstract_inverted_index')),'authors':authors,'identity_evidence':{'source_match':direct,'known_coauthor_match':shared,'method':'publication_reverse_verified','affiliations':[i['display_name'] for a in own for i in a.get('institutions',[])]},'openalex_keywords':w.get('keywords') or [],'openalex_topics':w.get('topics') or [],'raw_work_ids':[w['id']]}
   if key in published:published[key]['raw_work_ids'].append(w['id'])
   else:published[key]=record
  record={**old[fid],'status':'matched','identity_method':'publication_reverse_verified','identity_note':'Primary CV/homepage title or DOI plus byline; mixed secondary profiles not assigned','author_ids':approved,'candidates':candidates,'research_works':sorted(published.values(),key=lambda w:(w['year'] or 0,w['publication_date'] or ''),reverse=True),'research_count':len(published),'raw_work_count':len(raw),'quarantined_works':quarantine,'excluded_counts':dict(excluded),'resolution_evidence_file':'data/openalex_resolution/reverse_matches.json'}
  (DEST/(fid+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');decision.update({'status':'confirmed','published_work_count':len(published),'primary_source_work_matches':len(match['matched_works'])});decisions.append(decision)
 (OUT/'decisions.json').write_text(json.dumps(decisions,ensure_ascii=False,indent=2)+'\n');(OUT/'confirmed_faculty_ids.json').write_text(json.dumps([r['faculty_id'] for r in decisions if r['status']=='confirmed'],indent=2)+'\n')
 print(json.dumps({'confirmed':sum(r['status']=='confirmed' for r in decisions),'unresolved':sum(r['status']=='unresolved' for r in decisions),'split_profiles':sum(r['split_profile_confirmed'] for r in decisions),'published_links':sum(r.get('published_work_count',0) for r in decisions)}))
if __name__=='__main__':main()

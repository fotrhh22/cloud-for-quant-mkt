import unittest
from openalex_keyword_counts import aggregate_keywords,deduplicate_works
from directory_projection import directory_payload
class KeywordCountTests(unittest.TestCase):
 def work(self,id,doi=None,keywords=None):return {'id':id,'doi':doi,'title':'Paper','year':2025,'abstract':None,'venue':'Journal','url':id,'openalex_keywords':keywords or []}
 def kw(self,id='k',name='keyword',score=.5):return {'id':id,'display_name':name,'score':score}
 def test_one_vote_per_paper_even_repeated_keyword(self):
  r=aggregate_keywords([self.work('W1',keywords=[self.kw(),self.kw()])]);self.assertEqual(r,[{'id':'k','name':'keyword','count':1}])
 def test_duplicate_doi_versions_union_keywords(self):
  works=[self.work('W1','10.1234/a',[self.kw()]),self.work('W2','https://doi.org/10.1234/A',[self.kw(),self.kw('j','other')])]
  r=aggregate_keywords(works);self.assertEqual({x['id']:x['count'] for x in r},{'k':1,'j':1});self.assertEqual(len(deduplicate_works(works)),1)
 def test_same_work_id_deduplicates_with_missing_doi(self):
  self.assertEqual(aggregate_keywords([self.work('W1',keywords=[self.kw()]),self.work('W1','10.1/a',[self.kw()])])[0]['count'],1)
 def test_counts_ignore_score_year_and_custom_taxonomy(self):
  a=self.work('W1',keywords=[self.kw(score=.1)]);b=self.work('W2',keywords=[self.kw(score=.99)]);b['year']=1968
  self.assertEqual(aggregate_keywords([a,b])[0]['count'],2)
 def test_different_ids_are_not_merged_by_name(self):
  self.assertEqual(len(aggregate_keywords([self.work('W1',keywords=[self.kw('a'),self.kw('b')])])),2)
 def test_ties_sort_deterministically_and_empty_fields_skip(self):
  r=aggregate_keywords([self.work('W1',keywords=[self.kw('z','Zoo'),self.kw('a','Alpha'),{'id':'bad','display_name':''}])]);self.assertEqual([k['id'] for k in r],['a','z'])
 def test_projection_has_paper_keywords_and_count(self):
  p=directory_payload({'research_works':[self.work('W1',keywords=[self.kw()])]});self.assertEqual(p['keywords'][0]['count'],1);self.assertEqual(p['research_works'][0]['keywords'],[{'id':'k','name':'keyword'}])
 def test_original_openalex_metadata_preserved(self):
  self.assertEqual(deduplicate_works([self.work('W1',keywords=[self.kw(score=.73)])])[0]['openalex_keywords'][0]['score'],.73)
if __name__=='__main__':unittest.main()

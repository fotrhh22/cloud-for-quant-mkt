import unittest
from datetime import date
from prepare_faculty_ai_inputs import build_inputs
class InputsTests(unittest.TestCase):
 def person(self):return {'id':'f','name':'Anita Elberse','official_profile_url':'https://www.hbs.edu/faculty/example','assets':{},'research_works':[{'id':'W1','title':'Recent paper','year':2025,'publication_date':'2025-01-01','abstract':'A study.','openalex_keywords':[]},{'id':'W2','title':'Old paper','year':2010,'publication_date':'2010-01-01'},{'id':'W3','title':'Future issue','year':2027,'publication_date':'2027-01-01'}]}
 def school(self):return {'name':'Harvard University','business_school':'Harvard Business School'}
 def test_specific_bio_queries(self):
  b=build_inputs(self.person(),self.school(),date(2026,12,12))['bio'];self.assertEqual(b['seed_queries'][0],'Anita Elberse Harvard Business School bio');self.assertIn('education',b['output_fields']);self.assertEqual(b['tool'],'google_search')
 def test_research_context_is_separate_and_recent(self):
  r=build_inputs(self.person(),self.school(),date(2026,12,12))['recent_research'];self.assertEqual([p['id'] for p in r['papers']],['W1']);self.assertFalse(r['google_search']);self.assertEqual(r['future_dated_records_excluded'],1);self.assertNotIn('education',r)
 def test_missing_abstract_is_explicit(self):
  p=self.person();p['research_works'][0]['abstract']=None;r=build_inputs(p,self.school(),date(2026,12,12))['recent_research'];self.assertTrue(r['limitations'])
if __name__=='__main__':unittest.main()

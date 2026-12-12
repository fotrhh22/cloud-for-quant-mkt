import unittest,json
from collect_openalex_research import venue_for,author_name_matches,titlekey,ROOT
class ResearchTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());cls.journal=cls.policy['journals'][0]
 def work(self,typ='article',source=None):return {'id':'https://openalex.org/W-test-filter','title':'Advertising field experiment','type':typ,'primary_location':{'source':source or {'id':self.journal['source_ids'][0],'display_name':self.journal['name'],'type':'journal'}},'locations':[]}
 def test_repository_doi_excluded_even_if_misclassified(self):
  w=self.work();w['doi']='https://doi.org/10.2139/ssrn.123456';self.assertIsNone(venue_for(w,self.policy)[0])
 def test_conditional_journals_use_text_filter(self):
  for v in self.policy['conditional_journals']:
   w=self.work(source={'id':v['source_ids'][0],'display_name':v['name'],'type':'journal'});self.assertIsNotNone(venue_for(w,self.policy)[0],v['name'])
 def test_published_allowed(self):self.assertIsNotNone(venue_for(self.work(),self.policy)[0])
 def test_preprint_excluded_even_with_journal_location(self):self.assertIsNone(venue_for(self.work('preprint'),self.policy)[0])
 def test_ssrn_article_excluded(self):self.assertIsNone(venue_for(self.work(source={'id':'S-ssrn','display_name':'SSRN Electronic Journal','type':'repository'}),self.policy)[0])
 def test_generic_series_does_not_allow_every_conference(self):self.assertIsNone(venue_for(self.work(source={'id':'S-pmlr','display_name':'Proceedings of Machine Learning Research','type':'book series'}),self.policy)[0])
 def test_workshop_excluded(self):self.assertIsNone(venue_for(self.work(source={'id':'S-workshop','display_name':'International Conference on Machine Learning Workshops','type':'conference'}),self.policy)[0])
 def test_retraction_excluded(self):w=self.work();w['is_retracted']=True;self.assertIsNone(venue_for(w,self.policy)[0])
 def test_names(self):
  for a,b in [('Guenter Hitsch','Günter J. Hitsch'),('Pinar Yildirim','Pınar Yıldırım'),('Jean-Pierre Dube','Jean‐Pierre Dubé'),('John Hauser','John R. Hauser')]:self.assertTrue(author_name_matches(a,b))
  self.assertFalse(author_name_matches('Lan Luo','Luoyexin Shi'))
 def test_apostrophe_duplicates(self):self.assertEqual(titlekey("California's Firearm Excise Tax"),titlekey('California’s Firearm Excise Tax'))
if __name__=='__main__':unittest.main()

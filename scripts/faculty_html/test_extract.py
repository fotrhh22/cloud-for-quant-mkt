"""Regression checks for false data attribution, not layout snapshot tests."""
import unittest
from .extract import extract

CFG={'school':1,'scope':'main','about':None,'education':None,'research_interests':None,'work_cards':None}
class ExtractionTests(unittest.TestCase):
 def parse(self,body,**config):return extract('<main><h1>Ada Lee</h1>'+body+'</main>',{**CFG,**config},'Ada Lee','https://faculty.example.edu/ada')
 def test_biography_education_kept_as_evidence(self):
  d=self.parse('<h2>Biography</h2><p>Ada Lee received her Ph.D. from Example University. She studies digital advertising.</p>')
  self.assertTrue(d['education_mentions_in_about']);self.assertIsNone(d['education'])
  self.assertEqual(d['education_normalization_status'],'raw_evidence_not_degree_records')
 def test_education_does_not_include_next_section(self):
  d=self.parse('<div><h2>Education</h2><p>PhD, Example University, 2019</p><div><h2>Courses</h2><p>Never a degree</p></div></div>')
  self.assertEqual(d['education'],['PhD, Example University, 2019'])
 def test_collapsed_html_publication_is_collected(self):
  d=self.parse('<h2>Publications</h2><details class="paper"><summary>Ad auctions</summary><p>Lee (2025). Marketing Science.</p></details>',work_cards='.paper')
  self.assertEqual(d['works'][0]['title'],'Ad auctions')
 def test_paper_keywords_are_not_faculty_keywords(self):
  d=self.parse('<div class="publication"><h3>Keywords</h3><p>Auctions; ads</p></div>')
  self.assertIsNone(d['faculty_keywords'])
 def test_directory_card_is_not_identity(self):
  d=extract('<main><h1>Marketing Faculty</h1><h2>Ada Lee</h2></main>',CFG,'Ada Lee','https://faculty.example.edu/marketing')
  self.assertFalse(d['identity_confirmed'])
 def test_photo_is_url_not_binary_and_unrelated_excluded(self):
  d=self.parse('<img alt="University Logo" src="/logo.png"><img alt="Ada Lee" src="/ada.jpg">')
  self.assertEqual(d['photo_urls'],[{'url':'https://faculty.example.edu/ada.jpg','alt':'Ada Lee'}])
 def test_interests_and_keywords_stay_separate(self):
  d=self.parse('<h2>Research Interests</h2><p>Pricing</p><h2>Keywords</h2><p>Auctions</p>')
  self.assertEqual(d['research_interests'],['Pricing']);self.assertEqual(d['faculty_keywords'],['Auctions'])
if __name__=='__main__':unittest.main()

import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from refresh_research import guard
import openalex_client
class RefreshTests(unittest.TestCase):
 def cat(self,counts):return {'faculty':[{'id':k,'research_works':[{'id':str(i)} for i in range(n)]} for k,n in counts.items()]}
 def test_normal_refresh_and_new_papers(self):
  r=guard(self.cat({'a':10,'b':2}),self.cat({'a':11,'b':2}));self.assertEqual(r['after_links'],13)
 def test_large_drop_blocks_before_import(self):
  with self.assertRaises(ValueError):guard(self.cat({'a':10}),self.cat({'a':3}))
 def test_previously_nonempty_professor_zero_blocks(self):
  with self.assertRaises(ValueError):guard(self.cat({'a':1,'b':100}),self.cat({'a':0,'b':100}))
 def test_roster_change_is_not_silently_imported(self):
  with self.assertRaises(ValueError):guard(self.cat({'a':3}),self.cat({'b':3}))
 def test_explicit_override_is_recorded(self):
  r=guard(self.cat({'a':10}),self.cat({'a':1}),True);self.assertTrue(r['large_drop_override']);self.assertEqual(len(r['drop_flags']),1)
 def test_openalex_reads_ci_environment_without_dotenv(self):
  class Response:
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def read(self):return json.dumps({'results':[]}).encode()
  with tempfile.TemporaryDirectory() as folder:
   cache=Path(folder)/'cache';cache.mkdir()
   with patch.dict('os.environ',{'OPENALEX_API_KEY':'unit-test-key'},clear=True),patch.object(openalex_client,'ROOT',Path(folder)),patch.object(openalex_client,'CACHE',cache),patch.object(openalex_client,'COOLDOWN',0),patch.object(openalex_client,'LAST',0),patch('urllib.request.urlopen',return_value=Response()) as request:
    self.assertEqual(openalex_client.api('works',{'test':'1'}),{'results':[]});self.assertEqual(request.call_count,1)
 def test_ephemeral_runner_bootstrap_and_rebuild_preserve_profile_assets(self):
  import bootstrap_openalex_job,rebuild_research_catalog
  from collect_research_id_or_name import lookup_source_ids
  payload={'universities':[{'id':'u1','name':'University','business_school':'School'}],'faculty':[{'id':'f','name':'Faculty','university_id':'u1','assets':{'cv':{'url':'https://example.org/cv.pdf'}},'research_works':[{'id':'W-old','title':'Old paper'}]}],'sync':[{'faculty_id':'f','status':'matched','payload':{'author_ids':['A1'],'candidates':[],'excluded_counts':{}}}]}
  payload['conference_source_ids']=['https://openalex.org/S2']
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   with patch.object(bootstrap_openalex_job,'ROOT',root),patch.object(bootstrap_openalex_job,'query',return_value=json.dumps(payload)):
    result=bootstrap_openalex_job.bootstrap();self.assertEqual(result['faculty'],1)
   baseline=json.loads((root/'data/faculty_catalog.json').read_text())
   self.assertEqual(lookup_source_ids(baseline,{'journals':[{'source_ids':['https://openalex.org/S1']}]}),['S1','S2'])
   path=root/'data/openalex_collection/results.json';r=json.loads(path.read_text());self.assertEqual(r['records'][0]['author_ids'],['A1']);r['records'][0]['research_works']=[{'id':'W-new','title':'New paper','openalex_keywords':[{'id':'k','display_name':'keyword'}]}];path.write_text(json.dumps(r))
   with patch.object(rebuild_research_catalog,'ROOT',root):rebuild_research_catalog.rebuild()
   f=json.loads((root/'data/faculty_catalog.json').read_text())['faculty'][0];self.assertEqual(f['assets']['cv']['url'],'https://example.org/cv.pdf');self.assertEqual(f['keywords'][0]['count'],1);self.assertEqual(f['research_works'][0]['id'],'W-new')
if __name__=='__main__':unittest.main()

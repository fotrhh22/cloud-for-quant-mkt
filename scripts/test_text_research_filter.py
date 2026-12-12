import unittest
from text_research_filter import classify
class TextFilterTests(unittest.TestCase):
 def work(self,title,abstract=None):return {'id':'W-test','title':title,'abstract':abstract}
 def test_health_advertising_survives_biomedical_terms(self):
  self.assertEqual(classify(self.work('Advertising for cancer screening','Advertising reminders change consumer adoption of cancer screening, not tumor cells.'))['status'],'include')
 def test_molecular_application_of_ml_is_excluded(self):
  self.assertEqual(classify(self.work('Protein structure prediction','We use machine learning and statistical experiments to study protein and antibody structure.'))['status'],'exclude')
 def test_missing_abstract_requires_positive_title(self):
  self.assertEqual(classify(self.work('Structure of a superconducting material'))['status'],'exclude')
 def test_missing_abstract_positive_title_passes(self):
  self.assertEqual(classify(self.work('Advertising effectiveness'))['status'],'include')
 def test_missing_abstract_ambiguous_title_excluded(self):
  self.assertEqual(classify(self.work('Long ties accelerate noisy threshold-based contagions'))['status'],'exclude')
 def test_ambiguous_passes(self):
  self.assertEqual(classify(self.work('New perspectives','We present new findings and discuss their implications.'))['status'],'include')
 def test_general_method_passes(self):
  self.assertEqual(classify(self.work('Causal inference under interference','We propose a general method for program evaluation.'))['status'],'include')
 def test_no_author_identity_used(self):
  w=self.work('Ad revenue','Advertising on online platforms.');a=classify(w);w['authors']=[{'name':'Someone Else'}];self.assertEqual(a,classify(w))
 def test_substrings_do_not_create_marketing_signal(self):
  self.assertEqual(classify(self.work('Antibody targeting','Antibody targeting of protein receptors provides a biological intervention.'))['status'],'exclude')
 def test_decision_gate_uses_text_policy(self):
  from publication_text_utils import decision_for
  self.assertEqual(decision_for(self.work('Antibody targeting','Antibody and protein structure.'),'marketing-text-v2')['status'],'exclude')
 def test_current_policy_archive_and_restore_are_deterministic(self):
  from reapply_openalex_venue_policy import filter_record
  policy={'version':5,'journals':[],'conditional_journals':[{'source_ids':['S-test']}],'conditional_ai_filter':{'classifier_version':'marketing-text-v2'},'excluded_journals':[]}
  w={**self.work('Antibody targeting','Antibody and protein structure.'),'source_id':'S-test','venue_type':'journal','venue':'Nature'};r={'research_works':[w]}
  filter_record(r,policy);self.assertEqual(len(r['research_works']),0);self.assertEqual(len(r['policy_excluded_works']),1)
  r['policy_excluded_works'][0].update(title='Advertising experiment',abstract='We run an advertising field experiment.')
  filter_record(r,policy);self.assertEqual(len(r['research_works']),1);self.assertFalse(r['conditional_ai_pending'])
 def test_unsupported_old_ai_version_fails_closed(self):
  from publication_text_utils import decision_for
  with self.assertRaises(ValueError):decision_for(self.work('Advertising'),version='old-ai-version')
if __name__=='__main__':unittest.main()

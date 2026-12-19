"""Source identity, broad-keyword noise and decision regressions; no API calls."""
import unittest

from collect_conference_marketing import SOURCES, classify

SID = SOURCES['ICML']
KID = 'https://openalex.org/keywords/recommender-systems'


def work(title, abstract='', source=SID):
    return {'id': 'https://openalex.org/W1', 'title': title, 'abstract': abstract,
            'keywords': [{'id': KID, 'display_name': 'recommender systems'}],
            'primary_location': {'source': {'id': 'https://openalex.org/' + source}}}


class DecisionTests(unittest.TestCase):
    def decision(self, w):
        return classify(w, SID, {KID: {}})

    def test_wrong_source_fails_even_when_title_matches(self):
        self.assertEqual(self.decision(work('Online Advertising', source='S_OTHER'))['reason'], 'primary_source_id_mismatch')

    def test_marketing_title_and_adjacent_recommendation_have_distinct_reasons(self):
        self.assertEqual(self.decision(work('Contextual Online Pricing'))['reason'], 'direct_market_signal_in_title')
        self.assertEqual(self.decision(work('Reliable Recommendations'))['reason'], 'adjacent_recommendation_or_market_design_in_title')

    def test_keyword_alone_does_not_approve_generic_method(self):
        row = self.decision(work('Nonnegative Matrix Factorization', 'We propose a factorization algorithm with convergence guarantees.'))
        self.assertEqual(row['decision'], 'exclude')

    def test_incidental_example_and_missing_abstract_are_held(self):
        self.assertEqual(self.decision(work('A General Algorithm', 'Applications include advertising allocation.'))['decision'], 'uncertain')
        self.assertEqual(self.decision(work('A General Algorithm'))['decision'], 'uncertain')

    def test_consumer_trust_mention_does_not_approve_general_ai_policy(self):
        row = self.decision(work('AI and Fundamental Rights', 'Governance tools create legal certainty, consumer trust, and ethical competitiveness.'))
        self.assertEqual(row['decision'], 'exclude')

    def test_explicit_market_application_passes(self):
        row = self.decision(work('Policy Learning', 'We optimize incentives for sellers on an online marketplace.'))
        self.assertEqual(row['decision'], 'include')

    def test_api_keyword_mismatch_is_held(self):
        w = work('Online Advertising')
        w['keywords'] = []
        self.assertEqual(self.decision(w)['decision'], 'uncertain')


if __name__ == '__main__':
    unittest.main()

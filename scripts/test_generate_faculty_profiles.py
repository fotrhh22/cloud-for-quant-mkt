import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from generate_faculty_profiles import generate, parse_response, payload, translation_items, validate_sections


def response(value, grounding=None, finish='STOP'):
    return {'candidates': [{'finishReason': finish, 'content': {'parts': [{'text': json.dumps(value)}]},
                            'groundingMetadata': grounding or {}}]}


def inputs(papers=None):
    return {'bio': {'faculty_id': 'test-f', 'faculty_name': 'Test Name', 'seed_queries': ['Test bio']},
            'recent_research': {'faculty_name': 'Test Name', 'papers': papers or [],
                                'period_start': '2023-12-12', 'period_end': '2026-12-12', 'limitations': []}}


class ProfileTests(unittest.TestCase):
    def test_only_bio_enables_search(self):
        self.assertIn('tools', payload('bio', {}, True))
        self.assertNotIn('tools', payload('research', {}))
        self.assertNotIn('tools', payload('translate', {}))

    def test_reject_unknown_paper(self):
        with self.assertRaises(ValueError):
            validate_sections({'sections': [{'id': 'r1', 'text_en': 'Claim', 'paper_refs': ['P99']}]}, {'P1': {}})

    def test_translation_cannot_change_ids(self):
        with self.assertRaises(ValueError):
            translation_items(response({'items': [{'id': 'r2', 'text_ko': '번역'}]}), ['r1'])
        with self.assertRaises(ValueError):
            translation_items(response({'items': [{'id': 'r1', 'text_ko': '번역'}] * 2}), ['r1'])

    def test_truncated_response_rejected(self):
        with self.assertRaises(ValueError):
            parse_response(response({'bio_en': 'Partial'}, finish='MAX_TOKENS'))

    def test_no_recent_data_makes_no_calls(self):
        with tempfile.TemporaryDirectory() as d, patch('generate_faculty_profiles.request') as api:
            result = generate(inputs(), Path(d), part='recent')
            api.assert_not_called()
            self.assertEqual(result['recent_research']['status'], 'insufficient_data')
            self.assertEqual(result['recent_research']['sections'], [])

    def test_research_links_from_input_and_resume_without_calls(self):
        paper = {'id': 'https://openalex.org/W1', 'title': 'Actual title', 'url': 'https://doi.org/10.example/paper', 'abstract': 'Evidence'}
        replies = [response({'sections': [{'id': 'r1', 'text_en': 'English summary', 'paper_refs': ['P1']}]}),
                   response({'items': [{'id': 'r1', 'text_ko': '한국어 요약'}]})]
        with tempfile.TemporaryDirectory() as d, patch('generate_faculty_profiles.request', side_effect=replies) as api:
            first = generate(inputs([paper]), Path(d), part='recent')
            changed_date = inputs([paper])
            changed_date['recent_research']['period_end'] = '2026-12-13'
            second = generate(changed_date, Path(d), part='recent')
            self.assertEqual(api.call_count, 2)
            section = second['recent_research']['sections'][0]
            self.assertEqual(section['papers'][0]['title'], 'Actual title')
            self.assertEqual(section['papers'][0]['url'], paper['url'])
            self.assertEqual(section['text_ko'], '한국어 요약')
            self.assertEqual(first['recent_research']['sections'], second['recent_research']['sections'])
            for call in api.call_args_list:
                body = call.args[1]
                self.assertNotIn('tools', body)
                self.assertNotIn('seed_queries', body['contents'][0]['parts'][0]['text'])

    def test_ungrounded_bio_not_translated_or_published(self):
        with tempfile.TemporaryDirectory() as d, patch('generate_faculty_profiles.request', return_value=response({'bio_en': 'No evidence'})) as api:
            with self.assertRaises(ValueError):
                generate(inputs(), Path(d), part='bio')
            self.assertEqual(api.call_count, 1)
            self.assertFalse((Path(d) / 'test-f/profile-bio.json').exists())

    def test_bio_preserves_actual_search_queries(self):
        grounding = {'webSearchQueries': ['actual query'], 'groundingChunks': [{'web': {'uri': 'https://example.edu/profile', 'title': 'Official'}}],
                     'groundingSupports': [{'segment': {'startIndex': 0, 'endIndex': 8}, 'groundingChunkIndices': [0]}]}
        replies = [response({'bio_en': 'An English biography'}, grounding), response({'items': [{'id': 'bio', 'text_ko': '한국어 소개'}]})]
        with tempfile.TemporaryDirectory() as d, patch('generate_faculty_profiles.request', side_effect=replies):
            result = generate(inputs(), Path(d), part='bio')
            self.assertEqual(result['bio']['actual_queries'], ['actual query'])
            self.assertEqual(result['bio']['requested_queries'], ['Test bio'])
            self.assertEqual(result['bio']['grounding_metadata'], grounding)


if __name__ == '__main__':
    unittest.main()

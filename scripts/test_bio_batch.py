import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from run_bio_batch import classify, run

class BatchTests(unittest.TestCase):
    def test_503_is_separate_from_configuration(self):
        self.assertEqual(classify(RuntimeError('Gemini HTTP 503; response omitted')), 'http_503')
        self.assertEqual(classify(RuntimeError('Gemini HTTP 403; response omitted')), 'configuration')
        self.assertEqual(classify(ValueError('missing grounding')), 'validation')

    def test_saved_skipped_and_503_retried(self):
        inputs = [{'bio': {'faculty_id': 'old', 'faculty_name': 'Old'}}, {'bio': {'faculty_id': 'new', 'faculty_name': 'New'}}]
        with tempfile.TemporaryDirectory() as d:
            output = Path(d); (output/'old').mkdir()
            (output/'old/profile-bio.json').write_text(json.dumps({'bio': {'text_en': 'a', 'text_ko': 'b', 'sources': ['c']}}))
            with patch('run_bio_batch.generate', side_effect=[RuntimeError('Gemini HTTP 503; response omitted'), {}]) as api:
                status = run(inputs, output, workers=1, delays=(0,))
            self.assertEqual(status, {'old': 'saved', 'new': 'saved'})
            self.assertEqual(api.call_count, 2)
            self.assertTrue(all(c.args[0]['bio']['faculty_id'] == 'new' for c in api.call_args_list))
            events = json.loads((output/'bio-503-errors.json').read_text())
            self.assertEqual(events[0]['current_status'], 'saved')
            self.assertEqual(json.loads((output/'bio-other-errors.json').read_text()), [])

if __name__ == '__main__': unittest.main()

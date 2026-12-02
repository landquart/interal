import json
import os
from pathlib import Path
import tempfile
import unittest
from candidate_overlay import attach_candidate, load_candidate_overlay

ARCHIVE = Path(os.environ.get('INTERAL_STAGE641_ARCHIVE', Path(__file__).parent / 'verified.zip'))

class CandidateOverlayTests(unittest.TestCase):
    def test_exact_lookup_preserves_existing_authority(self):
        data = load_candidate_overlay(ARCHIVE)
        self.assertEqual(len(data), 144)
        key = ('et11:element:fac', 'it', 'artefatto')
        self.assertIn(key, data)
        for status in ('owner_eligible', 'owner_excluded', 'unresolved'):
            original = {'scope_resolution': {'status': status}, 'existing_confirmed_scopes': []}
            output = attach_candidate(original, data, *key)
            self.assertEqual(output['scope_resolution'], original['scope_resolution'])
            self.assertEqual(output['existing_confirmed_scopes'], [])
            self.assertEqual(output['article_local_spelling_candidate']['status'], 'candidate_only')
            self.assertNotIn('article_local_spelling_candidate', original)
        self.assertIsNone(attach_candidate({}, data, 'et11:element:fac', 'it', 'Artefatto')['article_local_spelling_candidate'])
        self.assertIsNone(attach_candidate({}, data, 'et11:element:other', 'it', 'artefatto')['article_local_spelling_candidate'])
        self.assertEqual(attach_candidate({'a': 1}, None, *key), {'a': 1})

    def test_wrong_archive_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'bad.zip'
            p.write_bytes(b'wrong')
            with self.assertRaises(ValueError):
                load_candidate_overlay(p)

if __name__ == '__main__':
    unittest.main()

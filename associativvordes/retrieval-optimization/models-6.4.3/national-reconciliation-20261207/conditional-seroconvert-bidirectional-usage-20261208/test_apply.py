import json,unittest
from pathlib import Path
from apply import exact_attachment
class ExactTests(unittest.TestCase):
 def test_donor_is_whole_verb(self):
  d=next(iter(json.loads(Path('input.json').read_text()).values()))
  self.assertTrue(exact_attachment(d['child']['word'],d['parent']['word'],d['prefix'],d['child']['equation']))
  self.assertFalse(exact_attachment('seroconvert','vert',d['prefix'],d['child']['equation']))
 def test_reverse_language_has_sense_limit(self):
  d=next(iter(json.loads(Path('input.json').read_text()).values()))
  self.assertEqual(d['parent']['sense_id'],'en-convert-en-verb-EVhpkdqr')
  self.assertIn('and back again',d['child']['citation']['lexical_excerpt'])
  self.assertIn('not asserted',d['child']['citation']['sense_boundary'])

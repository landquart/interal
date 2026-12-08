import json,unittest
from pathlib import Path
from apply import exact_attachment
class ExactTests(unittest.TestCase):
 def test_donor_is_whole_noun(self):
  d=next(iter(json.loads(Path('input.json').read_text()).values()))
  self.assertTrue(exact_attachment(d['child']['word'],d['parent']['word'],d['prefix'],d['child']['equation']))
  self.assertFalse(exact_attachment('autoaggression','aggress',d['prefix'],d['child']['equation']))
 def test_independent_sense_is_not_broader_homonym(self):
  d=next(iter(json.loads(Path('input.json').read_text()).values()))
  self.assertEqual(d['child']['glosses'],['The behaviour of autoaggressive antibodies'])
  self.assertEqual(d['parent']['sense_id'],'en-aggression-en-noun-QigDADXT')

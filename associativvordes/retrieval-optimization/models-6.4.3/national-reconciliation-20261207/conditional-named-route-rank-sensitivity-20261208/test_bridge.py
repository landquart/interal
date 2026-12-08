import json,unittest
from pathlib import Path
from apply import validate_boundary
class Boundaries(unittest.TestCase):
 def test_named_counterfactuals_do_not_change_primary(self):
  data=json.loads(Path('input.json').read_text())
  self.assertEqual(len(data),4)
  self.assertTrue(all(validate_boundary(x) for x in data.values()))
 def test_evidence_does_not_authorize_mutating_members_or_rank(self):
  d=next(iter(json.loads(Path('input.json').read_text()).values()))
  for k in ('admission','ranking_changed','frequency_changed'):
   self.assertFalse(validate_boundary(d|{k:True}))
  self.assertFalse(validate_boundary(d|{'disposition':'resolved'}))

import json,unittest
from pathlib import Path
from apply import RANK
class Contract(unittest.TestCase):
 def test_both_ranking_mirrors_are_declared(self):
  self.assertEqual(RANK,('stage643_model_rank','stage643_working_rank'))
 def test_external_only_no_unverified_ipm(self):
  h=json.loads(Path('input.json').read_text())
  self.assertEqual(h['first_formative'],'-er:agent')
  self.assertEqual(h['model_status'],'external_only_formation_defined_not_admitted')
  self.assertFalse(h['approved_ipm_changed'])
  self.assertTrue(h['eligible_for_new_rank_only_after_separate_membership_and_frequency_validation'])

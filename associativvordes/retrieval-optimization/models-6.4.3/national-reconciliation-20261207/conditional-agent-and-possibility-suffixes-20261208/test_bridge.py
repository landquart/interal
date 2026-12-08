import json,unittest
from pathlib import Path
from apply import RANK
class Contract(unittest.TestCase):
 def test_both_ranking_mirrors_are_declared(self):
  self.assertEqual(RANK,('stage643_model_rank','stage643_working_rank'))
 def test_formations_do_not_claim_membership(self):
  h=json.loads(Path('input.json').read_text())
  self.assertEqual({x['first_formative'] for x in h.values()},{'-er:agent','-ability:possibility'})
  self.assertTrue(all(x['model_status']=='external_only_formation_defined_not_admitted' and x['eligible_for_new_rank_only_after_separate_membership_and_frequency_validation'] for x in h.values()))

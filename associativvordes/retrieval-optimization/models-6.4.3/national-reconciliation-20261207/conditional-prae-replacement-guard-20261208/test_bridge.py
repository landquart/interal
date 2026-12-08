import json,unittest
from pathlib import Path
from apply import RANK
class Contract(unittest.TestCase):
 def test_both_ranking_mirrors_are_declared(self):
  self.assertEqual(RANK,('stage643_model_rank','stage643_working_rank'))
 def test_positive_parent_not_claimed(self):
  h=json.loads(Path('input.json').read_text())
  self.assertEqual(h['recorded_model'],'stage643:model:dic:en:prefix:before:prae')
  self.assertEqual(h['source_equation'],'From retro- + predict.')
  self.assertEqual(h['sense_status'],'positive formation not settled')

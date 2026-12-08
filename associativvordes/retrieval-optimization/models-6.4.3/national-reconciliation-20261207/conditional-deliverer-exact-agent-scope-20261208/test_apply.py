import copy,json,unittest
from pathlib import Path
from apply import exact
class ExactTests(unittest.TestCase):
 def setUp(self):self.d=json.loads(Path('input.json').read_text())
 def test_both_distinct_source_slots_are_required(self):
  self.assertTrue(exact(self.d));t=copy.deepcopy(self.d);t['other_source'][2]=0
  self.assertFalse(exact(t))
 def test_nonrescue_head_retains_the_exact_postroot_suffix(self):
  t=copy.deepcopy(self.d);t['root_variant']='liber';self.assertFalse(exact(t))
  t=copy.deepcopy(self.d);t['source_equation']='From deliverance.';self.assertFalse(exact(t))

import copy,json,unittest
from pathlib import Path
from apply import exact
class Test(unittest.TestCase):
 def setUp(self):self.d=json.loads(Path(__file__).with_name('input.json').read_text())
 def test_guard_detailed_origin_reading(self):
  self.assertTrue(exact(self.d))
  for k,v in [('sense','privation of life'),('direct_parent','animation')]:
   d=copy.deepcopy(self.d);d['sources']['ned'][k]=v
   self.assertFalse(exact(d))
 def test_exact_frozen_slot_only(self):
  d=copy.deepcopy(self.d);d['source'][2]=1
  self.assertFalse(exact(d))

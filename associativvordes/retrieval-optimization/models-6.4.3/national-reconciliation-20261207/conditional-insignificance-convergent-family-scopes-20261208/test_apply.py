import copy,json,unittest
from pathlib import Path
from apply import exact
class ConvergenceTests(unittest.TestCase):
 def setUp(self):self.ds=list(json.loads(Path('input.json').read_text()).values())
 def test_both_families_independent(self):
  self.assertEqual({d['family'] for d in self.ds},{'et11:family:sign','et11:family:fac'})
  self.assertEqual(len({d['first'] for d in self.ds}),2)
  self.assertTrue(all(exact(d) for d in self.ds))
 def test_a_distinct_first_donor_does_not_close(self):
  d=copy.deepcopy(self.ds[0]);d['sources']['formations']['adjectival_nominalization'][-1]='undocumented';self.assertFalse(exact(d))

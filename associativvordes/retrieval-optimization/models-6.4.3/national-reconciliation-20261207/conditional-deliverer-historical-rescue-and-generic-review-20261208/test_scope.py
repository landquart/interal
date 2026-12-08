import copy,json,unittest
from pathlib import Path
from apply import exact,REF
class Test(unittest.TestCase):
 def setUp(self):
  self.d=dict(reference=REF,family='et11:family:liber',sources=json.loads(Path(__file__).with_name('sources.json').read_text()))
 def test_scope_and_exact_nominal_donor(self):
  self.assertTrue(exact(self.d))
  for path,value in [(('ned','scope'),'transfer'),(('ned','explicit_route'),'surface suffixation'),(('anglo_norman','exact_variant'),'delivrer')]:
   a=copy.deepcopy(self.d);a['sources'][path[0]][path[1]]=value
   self.assertFalse(exact(a))
 def test_preserve_generic(self):
  a=copy.deepcopy(self.d);a['sources']['generic_slot_unchanged']=False
  self.assertFalse(exact(a))

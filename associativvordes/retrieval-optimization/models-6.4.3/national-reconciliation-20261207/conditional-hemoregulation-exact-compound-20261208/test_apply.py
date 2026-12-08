import copy,json,unittest
from pathlib import Path
import apply
class Test(unittest.TestCase):
 def setUp(self):
  self.d=dict(reference=apply.REF,family='et11:family:regul',sources=json.loads(Path(__file__).with_name('sources.json').read_text()))
 def test_exact_frozen_source_and_native_witness(self):
  self.assertTrue(apply.exact(self.d))
  for k,v in [('accession','OTHER'),('native_english_running_prose',False)]:
   x=copy.deepcopy(self.d);x['sources']['english_usage'][k]=v
   self.assertFalse(apply.exact(x))
 def test_no_scope_transfer(self):
  for key,val in [('family','et11:family:reg'),('reference','hemoregulatory\tadj')]:
   self.assertFalse(apply.exact(dict(self.d,**{key:val})))
if __name__=='__main__':unittest.main()

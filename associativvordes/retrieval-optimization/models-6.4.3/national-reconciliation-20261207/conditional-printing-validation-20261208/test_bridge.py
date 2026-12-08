import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_explicit_native_heads(self):
  self.assertTrue(exact_attachment('photocompose','compose','photo-','From photo- + compose.'))
  self.assertTrue(exact_attachment('photocomposition','composition','photo-','From photo- + composition.'))
  self.assertFalse(exact_attachment('photocomposition','compose','photo-','From photo- + composition.'))
  self.assertTrue(exact_attachment('crossvalidate','validate','cross-','From cross- + validate.'))
 def test_shared_comparison_reconciliation_requires_all_source_slots(self):
  rule={'target':'A','live':['B'],'archived':[]}
  scope={'model':'A','source':['test',1,0,'digest','test-id']}
  hold={'live':['B'],'secondary':['B'],'archived':[],'every_primary_source':[scope['source']]}
  self.assertTrue(eligible([('key',scope,hold)],rule))
  self.assertFalse(eligible([('key',scope,hold|{'every_primary_source':[scope['source'],['other']]})],rule))
  self.assertFalse(eligible([('key',scope,hold|{'secondary':['C']})],rule))
if __name__=='__main__':unittest.main()

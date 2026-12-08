import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('distributary','distribute','-ary','From distribute + -ary.'))
  self.assertTrue(exact_attachment('bronchoprovocation','provocation','broncho-','From broncho- + provocation.'))
  self.assertFalse(exact_attachment('bronchoprovocation','provoke','broncho-','From broncho- + provocation.'))
 def test_mirrors_conserve_exact_source_identity(self):
  e={'target':'A','live':['B'],'archived':[]}
  noun={'model':'A','source':['ref',150,0,'h','noun-id']}
  pe={'live':['B'],'secondary':['B'],'archived':[],'every_primary_source':[noun['source']]}
  self.assertTrue(eligible([('key',noun,pe)],e))
  self.assertFalse(eligible([('key',noun,pe|{'secondary':['C']})],e))

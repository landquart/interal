import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('outvalue','value','out-','From out- + value.'))
  self.assertTrue(exact_attachment('ultrarevolutionary','revolutionary','ultra-','From ultra- + revolutionary.'))
  self.assertFalse(exact_attachment('ultrarevolutionary','revolution','ultra-','From ultra- + revolutionary.'))
 def test_mirrors_do_not_collapse_pos(self):
  e={'target':'A','live':['B'],'archived':[]}
  noun={'model':'A','source':['ref',150,0,'h','noun-id']}
  pe={'live':['B'],'secondary':['B'],'archived':[],'every_primary_source':[noun['source']]}
  self.assertTrue(eligible([('key',noun,pe)],e))
  self.assertFalse(eligible([('key',noun,pe|{'every_primary_source':[noun['source'],['ref',151,0,'h','adj-id']]})],e))

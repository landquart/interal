import unittest
from apply import exact_attachment
from reconcile import eligible
class Bridge(unittest.TestCase):
 def test_does_not_replace_root_or_guess_donor(self):
  e='From micro- + adventure, popularized by Alastair Humphreys.'
  self.assertTrue(exact_attachment('microadventure','adventure','micro-',e))
  self.assertFalse(exact_attachment('microadventure','venture','micro-',e))
 def test_exact_slot_coverage_and_mirrors(self):
  rule={'target':'A','live':[],'archived':['B']}
  scope={'model':'A','source':['test',1,0,'digest','test-id']}
  hold={'live':[],'secondary':[],'archived':['B'],'every_primary_source':[scope['source']]}
  self.assertTrue(eligible([('key',scope,hold)],rule))
  self.assertFalse(eligible([('key',scope,hold|{'every_primary_source':[scope['source'],['other']]})],rule))
  self.assertFalse(eligible([('key',scope,hold|{'secondary':['B']})],rule))

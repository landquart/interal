import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('micromanipulation','manipulation','micro-','From micro- + manipulation.'))
  self.assertTrue(exact_attachment('antiemotional','emotional','anti-','From anti- + emotional.'))
  self.assertTrue(exact_attachment('nanoaggression','aggression','nano-','From nano- + aggression.'))
  self.assertFalse(exact_attachment('nanoaggression','aggress','nano-','From nano- + aggression.'))
 def test_archived_scope_exact(self):
  e={'target':'A','live':[],'archived':['B']}
  scope={'model':'A','source':['ref',150,0,'h','id']}
  h={'live':[],'secondary':[],'archived':['B'],'every_primary_source':[scope['source']]}
  self.assertTrue(eligible([('key',scope,h)],e))
  self.assertFalse(eligible([('key',scope,h|{'every_primary_source':[scope['source'],['other-sense']]})],e))

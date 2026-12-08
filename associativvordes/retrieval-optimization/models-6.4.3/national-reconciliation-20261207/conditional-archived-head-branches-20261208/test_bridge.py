import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('accompanable','accompany','-able','From accompany + -able.'))
  self.assertFalse(exact_attachment('accompanable','company','-able','From accompany + -able.'))
  self.assertTrue(exact_attachment('neuroemotional','emotional','neuro-','From neuro- + emotional.'))
 def test_archived_scope_exact(self):
  scope={'model':'target','source':['ref',1,0,'digest','id']}
  expected={'target':'target','live':[],'archived':['old']}
  h={'live':[],'secondary':[],'archived':['old'],'every_primary_source':[scope['source']]}
  self.assertTrue(eligible([('key',scope,h)],expected))
  self.assertFalse(eligible([('key',scope,h|{'archived':['other']})],expected))
  self.assertFalse(eligible([('key',scope,h|{'every_primary_source':[scope['source'],['other']]})],expected))

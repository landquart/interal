import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_backformation_record_required(self):
  self.assertTrue(exact_attachment('wordprocess','process','word-','From word + process, back-formation from wordprocessor.'))
  self.assertFalse(exact_attachment('wordprocess','process','word-','From word- + process.'))
 def test_mirrors_both_match(self):
  a=dict(model='A',source=['S',1,0,'h','id-a'])
  h=dict(live=['B'],secondary=['B'],archived=[],every_primary_source=[a['source']])
  e=dict(target='A',live=['B'],archived=[])
  self.assertTrue(eligible([('a',a,h)],e))
  self.assertFalse(eligible([('a',a,h|{'secondary':['C']})],e))

import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('superinjection','injection','super-','From super- + injection.'))
  self.assertTrue(exact_attachment('biomanipulation','manipulation','bio-','From bio- + manipulation.'))
  self.assertFalse(exact_attachment('superinjection','inject','super-','From super- + injection.'))
 def test_shared_comparison_requires_exact_meanings(self):
  a=dict(model='A',source=['S',1,0,'h','id-a'])
  b=dict(model='A',source=['S',1,1,'h','id-b'])
  hold=dict(live=['B'],secondary=['B'],archived=[],every_primary_source=[a['source'],b['source']])
  expected=dict(target='A',live=['B'],archived=[])
  self.assertTrue(eligible([('a',a,hold),('b',b,hold)],expected))
  self.assertFalse(eligible([('a',a,hold)],expected))

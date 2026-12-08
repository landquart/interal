import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_head_only(self):
  self.assertTrue(exact_attachment('concretize','concrete','-ize','From concrete + -ize.'))
  self.assertFalse(exact_attachment('concretize','concretion','-ize','From concrete + -ize.'))
 def test_shared_comparison_requires_both_exact_readings(self):
  a=dict(model='A',source=['S',1,0,'h','id-a'])
  b=dict(model='A',source=['S',1,1,'h','id-b'])
  hold=dict(live=[],secondary=[],archived=['B'],every_primary_source=[a['source'],b['source']])
  expected=dict(target='A',live=[],archived=['B'])
  self.assertTrue(eligible([('a',a,hold),('b',b,hold)],expected))
  self.assertFalse(eligible([('a',a,hold)],expected))

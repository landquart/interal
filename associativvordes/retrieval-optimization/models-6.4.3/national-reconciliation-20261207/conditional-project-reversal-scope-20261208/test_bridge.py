import unittest
from apply import exact_attachment
from reconcile import eligible
class Forms(unittest.TestCase):
 def test_named_head_only(self):
  self.assertTrue(exact_attachment('deproject','project','de-','From de- + project.'))
  self.assertFalse(exact_attachment('deproject','ject','de-','From de- + project.'))
 def test_guard_exact_retired_record(self):
  a=dict(model='A',source=['S',1,0,'h','id-a'])
  h=dict(live=[],secondary=[],archived=['B'],every_primary_source=[a['source']])
  e=dict(target='A',live=[],archived=['B'])
  self.assertTrue(eligible([('a',a,h)],e))
  self.assertFalse(eligible([('a',a,h|{'archived':['C']})],e))

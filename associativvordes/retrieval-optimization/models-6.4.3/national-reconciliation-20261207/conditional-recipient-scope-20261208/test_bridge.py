import unittest
from reconcile import eligible
from apply import exact_attachment
class BridgeTest(unittest.TestCase):
 def test_both_senses_before_one_reference_move(self):
  p0=['ed',11,0,'h','s0'];p1=['ed',11,1,'h','s1']
  h=dict(live=['from'],secondary=['from'],archived=[],every_primary_source=[p0,p1])
  e=dict(target='to',live=['from'],archived=[])
  a=('a',dict(source=p0,model='to'),h);b=('b',dict(source=p1,model='to'),h)
  self.assertFalse(eligible([a],e));self.assertTrue(eligible([a,b],e))
  self.assertFalse(eligible([a,a],e))
 def test_no_spelling_only_formation(self):
  self.assertTrue(exact_attachment('miscorrect','correct','mis-','From mis- + correct.'))
  self.assertFalse(exact_attachment('miscorrect','correct','mis-','From mis- + correct. Alternative route.'))
if __name__=='__main__':unittest.main()

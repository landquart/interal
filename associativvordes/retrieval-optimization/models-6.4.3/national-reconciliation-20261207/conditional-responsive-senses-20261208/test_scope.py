import unittest
from resolve import equation,valid_pos
from reconcile import eligible
class Scope(unittest.TestCase):
 def test_correct_head_and_attachment(self):
  self.assertEqual(equation('From mis- + assignment.','mis-','assignment','prefix'),'From mis- + assignment.')
  self.assertIsNone(equation('From mis- + assign.','mis-','assignment','prefix'))
  self.assertTrue(valid_pos('verb','verb','counter-','transport'))
  self.assertFalse(valid_pos('verb','noun','counter-','transport'))
 def test_shared_slots_or_mismatched_mirrors_held(self):
  a=['edition',4,0,'h','s0'];b=['edition',4,1,'h','s1']
  exp={'target':'A','live':['B'],'archived':[]}
  h=dict(live=['B'],secondary=['B'],archived=[],every_primary_source=[a,b])
  p=[(str(i),dict(model='A',source=s),h)for i,s in enumerate([a,b])]
  self.assertTrue(eligible(p,exp))
  self.assertFalse(eligible(p[:1],exp))
  self.assertFalse(eligible(p[:1]*2,exp))
  self.assertFalse(eligible([(p[0][0],p[0][1],h|{'secondary':['C']}),p[1]],exp))
if __name__=='__main__':unittest.main()

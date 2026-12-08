import unittest
from resolve import equation,valid_pos
from reconcile import eligible
class Scope(unittest.TestCase):
 def test_does_not_reduce_documented_head(self):
  self.assertEqual(equation('From motivation + -less.','-less','motivation','suffix'),'From motivation + -less.')
  self.assertIsNone(equation('From motive + -less.','-less','motivation','suffix'))
  self.assertTrue(valid_pos('noun','adj','-less','motivation'))
  self.assertFalse(valid_pos('noun','adj','-less','motive'))
 def test_unknown_slot_does_not_move_a_word_level_bound(self):
  x=['a',1,0,'h','x']; y=['a',1,1,'h','y']
  d={'target':'A','live':[],'archived':['B']}
  r={'live':[],'secondary':[],'archived':['B'],'every_primary_source':[x,y]}
  p=[(i,dict(model='A',source=s),r)for i,s in enumerate([x,y])]
  self.assertTrue(eligible(p,d))
  self.assertFalse(eligible(p[:1],d))
if __name__=='__main__':unittest.main()

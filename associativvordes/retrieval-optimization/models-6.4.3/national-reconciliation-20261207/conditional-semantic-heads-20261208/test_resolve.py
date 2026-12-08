import unittest
from resolve import equation, rank_safe, scope_ok
from queue_after import apply
class Tests(unittest.TestCase):
 def test_explicit_and_unambiguous(self):
  self.assertEqual(equation('From micro- + component.','micro-','component'),'From micro- + component.')
  self.assertIsNone(equation('From micro- + composition.','micro-','component'))
  self.assertIsNone(equation('From micro- + component.\nFrom composition.','micro-','component'))
 def test_mirrors(self):
  row=[('component',['external','microcomponent\tnoun',8])]
  self.assertTrue(rank_safe(row,row,[],'component'))
  self.assertFalse(rank_safe(row,row,[],'composition'))
  self.assertFalse(rank_safe(row,[],[],'component'))
  self.assertFalse(rank_safe(row,row,['retired'],'component'))
 def test_protected(self):
  slot={'status':'undecided','holds':[]}
  q={'slots':[slot],'supplementary_slots':[],'all_prior_source_roles':[]}
  x={'slot':slot,'prior_roles':[]}
  self.assertTrue(scope_ok(q,x,False))
  self.assertFalse(scope_ok(q|{'slots':[slot,slot]},x,False))
  self.assertFalse(scope_ok(q,x,True))
  self.assertFalse(scope_ok(q,x|{'prior_roles':[{}]},False))
  self.assertFalse(scope_ok(q|{'all_prior_source_roles':[{}]},x,False))
if __name__=='__main__':unittest.main()

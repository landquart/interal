import unittest, math
from finalize import apply_cap,envelope_witnesses
from original_caps import rounded,upper,valid
from wac_envelope import nkey,DEN
from recover_caps import BASE
from full_scan import recalc
from recorded_pool import strictly_above
from audit_final import f_of
class TestCloseout(unittest.TestCase):
 def test_unknown_upper(self): self.assertEqual(apply_cap([0,None],2),[0,2])
 def test_known_upper(self): self.assertEqual(apply_cap([1,2],3),[1,2])
 def test_point(self): self.assertEqual(apply_cap([2,2],3),[2,2])
 def test_conflict(self):
  with self.assertRaises(ValueError):apply_cap([2,3],1)
 def test_zero_original(self): self.assertEqual(apply_cap([0,None],0),[0,0])
 def test_rounding(self):
  for n in range(10):
   self.assertGreaterEqual(upper(n,1234567),n*1e6/1234567);self.assertLessEqual(rounded(n,1234567),upper(n,1234567))
 def test_spelling(self): self.assertTrue(valid('Wörter'));self.assertFalse(valid('foo-bar'))
 def test_strict(self): self.assertTrue(strictly_above(2,[1]));self.assertFalse(strictly_above(2,[2]))
 def test_witness(self):
  a=envelope_witnesses({'a':[1,3],'b':[2,4]},['a','b']);self.assertEqual(a[0]['max_other_lower'],2);self.assertEqual(a[1]['candidate_at_upper'],4)
 def test_F(self):
  cfg={'a':{'category':'subtitles'},'b':{'category':'subtitles'},'c':{'category':'web'}};iv={'a':[0,2],'b':[4,8],'c':[6,None]};f,_=recalc(cfg,iv)
  for x,y in zip(f,f_of(iv,cfg)):self.assertAlmostEqual(x,y,places=12)
 def test_envelope_scope(self):
  self.assertEqual(nkey('A-b!'),nkey('ab'))
  self.assertEqual(nkey('WÖRTER'),nkey('wörter'))
 def test_floor_not_zero(self):
  for den in DEN.values():
   self.assertGreater(upper(100,den),0)
   self.assertGreaterEqual(upper(100,den),100*1e6/den)
 def test_floor_not_point(self):
  self.assertEqual(apply_cap([0,None],upper(100,DEN['en'])),[0,upper(100,DEN['en'])])
if __name__=='__main__':unittest.main()

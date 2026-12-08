import unittest
from apply import exact_attachment
class ExactTest(unittest.TestCase):
 def test_whole_heads(self):
  for w,h,p in [('unimodal','modal','uni-'),('semiregular','regular','semi-'),('micromanipulation','manipulation','micro-')]:
   self.assertTrue(exact_attachment(w,h,p,f'From {p} + {h}.'))
 def test_refuse_competing_claims_and_scope_shifts(self):
  self.assertFalse(exact_attachment('micromanipulation','manipulate','micro-','From micro- + manipulation.'))
  self.assertFalse(exact_attachment('unimodal','modal','uni-','From uni- + modal, or a later abbreviation.'))

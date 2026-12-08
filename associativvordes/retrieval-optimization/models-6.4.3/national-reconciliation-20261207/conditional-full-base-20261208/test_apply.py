import unittest
from apply import exact_attachment
class ExactTest(unittest.TestCase):
 def test_leave_whole_earlier_head(self):
  self.assertTrue(exact_attachment('impredictable','predictable','im-','From im- + predictable.'))
  self.assertFalse(exact_attachment('impredictable','predict','im-','From im- + predictable.'))
  self.assertTrue(exact_attachment('magnetotransport','transport','magneto-','From magneto- + transport.'))
 def test_refuse_competing_claims_and_substrings(self):
  self.assertFalse(exact_attachment('amortal','mortal','a-','From a- + mortal, or from French.'))
  self.assertFalse(exact_attachment('supramental','mental','supra-','From supra- + mental. Also elsewhere.'))
if __name__=='__main__':unittest.main()

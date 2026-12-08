import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_whole_earlier_noun(self):
  for w,h,p in [('preformation','formation','pre-'),('bioremoval','removal','bio-'),('infacility','facility','in-')]:
   self.assertTrue(exact_attachment(w,h,p,f'From {p} + {h}.'))
 def test_not_a_shorter_stem(self):
  self.assertFalse(exact_attachment('preformation','form','pre-','From pre- + formation.'))
  self.assertFalse(exact_attachment('bioremoval','move','bio-','From bio- + removal.'))

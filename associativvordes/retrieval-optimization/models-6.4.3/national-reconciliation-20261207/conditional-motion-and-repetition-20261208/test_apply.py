import unittest
from apply import exact_attachment
class ExactTest(unittest.TestCase):
 def test_documented_attachment_with_and_without_gloss(self):
  self.assertTrue(exact_attachment('pedomotive','motive','pedo-','From pedo- (“foot”) + motive.'))
  self.assertTrue(exact_attachment('magnetomotive','motive','magneto-','From magneto- + motive.'))
 def test_outer_repeat_does_not_remove_inner_prefix(self):
  self.assertTrue(exact_attachment('reimpose','impose','re-','From re- + impose.'))
  self.assertFalse(exact_attachment('reimpose','pose','re-','From re- + impose.'))
 def test_reject_ambiguous_alternative(self):
  self.assertFalse(exact_attachment('remotivation','motivation','re-','From re- + motivation, or from French.'))

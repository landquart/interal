import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_both_frozen_alternatives_preserved(self):
  self.assertTrue(exact_attachment('seropositivity','positivity','sero-','From seropositive + -ity, or sero- + positivity.'))
  self.assertFalse(exact_attachment('seropositivity','positivity','sero-','From seropositive + -ity.'))
  self.assertFalse(exact_attachment('seropositivity','positive','sero-','From seropositive + -ity, or sero- + positivity.'))
 def test_mobility_nominalization_preserves_adjective_head(self):
  self.assertTrue(exact_attachment('motiveness','motive','-ness','From motive + -ness.'))
  self.assertFalse(exact_attachment('motiveness','mot','-ness','From motive + -ness.'))

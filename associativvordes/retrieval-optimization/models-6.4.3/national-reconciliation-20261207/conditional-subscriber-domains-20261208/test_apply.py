import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_both_specialized_agentive_heads(self):
  self.assertTrue(exact_attachment('nonsubscriber','subscriber','non-','From non- + subscriber.'))
  self.assertTrue(exact_attachment('oversubscriber','subscriber','over-','From over- + subscriber.'))
 def test_refuse_shift_to_bare_verb(self):
  self.assertFalse(exact_attachment('oversubscriber','subscribe','over-','From over- + subscriber.'))

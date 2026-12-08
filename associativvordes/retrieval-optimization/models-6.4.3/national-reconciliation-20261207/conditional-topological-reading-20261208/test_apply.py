import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_named_head_only(self):
  self.assertTrue(exact_attachment('semiregular','regular','semi-','From semi- + regular.'))
  self.assertFalse(exact_attachment('semiregular','regul','semi-','From semi- + regular.'))

import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_named_heads(self):
  self.assertTrue(exact_attachment('constantness','constant','-ness','From constant + -ness.'))
  self.assertTrue(exact_attachment('nonmotive','motive','non-','From non- + motive.'))
  self.assertFalse(exact_attachment('constantness','st','-ness','From constant + -ness.'))

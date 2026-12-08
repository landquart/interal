import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_verified_outer_qualifiers(self):
  self.assertTrue(exact_attachment('misvalue','value','mis-','From mis- + value.'))
  self.assertTrue(exact_attachment('hypervalue','value','hyper-','From hyper- + value.'))
 def test_refuse_unattested_latin_surface_substitution(self):
  self.assertFalse(exact_attachment('misvalue','valere','mis-','From mis- + value.'))

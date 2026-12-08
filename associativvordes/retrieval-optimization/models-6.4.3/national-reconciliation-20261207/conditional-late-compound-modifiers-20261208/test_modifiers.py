import unittest
from apply_late_modifiers import formation
class ExplicitFormations(unittest.TestCase):
 def test_compound_modifier(self):
  self.assertTrue(formation('From crypto- (“cryptographic”) + currency.','crypto-','currency'))
 def test_refuses_unqualified_inference(self):
  self.assertFalse(formation('Related to currency in the cyber domain.','cyber-','currency'))
 def test_refuses_multiple_routes(self):
  self.assertFalse(formation('From crypto- + currency.\nFrom a German borrowing.','crypto-','currency'))
 def test_refuses_different_parent(self):
  self.assertFalse(formation('From photo- + sensation.','photo-','sensor'))
 def test_refuses_surface_similarity(self):
  self.assertFalse(formation('From photo- + sensory.','photo-','sensor'))

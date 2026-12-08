import unittest
from apply import exact_attachment
class ExactTest(unittest.TestCase):
 def test_three_prefixes_keep_the_parent_whole(self):
  self.assertTrue(exact_attachment('reexpose','expose','re-','From re- + expose.'))
  self.assertTrue(exact_attachment('unartificial','artificial','un-','From un- + artificial.'))
  self.assertTrue(exact_attachment('overmodest','modest','over-','From over- + modest.'))
 def test_morphology_does_not_authorize_an_alternate(self):
  self.assertFalse(exact_attachment('reexpose','pose','re-','From re- + expose.'))
  self.assertFalse(exact_attachment('unartificial','artificial','un-','From un- + artificial, or borrowed.'))
 def test_coiner_source_is_exact(self):
  self.assertTrue(exact_attachment('microadventure','adventure','micro-','From micro- + adventure, popularized by Alastair Humphreys.'))
  self.assertFalse(exact_attachment('microadventure','venture','micro-','From micro- + adventure, popularized by Alastair Humphreys.'))

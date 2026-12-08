import unittest
from apply import exact_attachment
class Forms(unittest.TestCase):
 def test_named_coinage_only_with_exact_head(self):
  e='From trans- + motivation, coined by the scholar Gérard Genette.'
  self.assertTrue(exact_attachment('transmotivation','motivation','trans-',e))
  self.assertFalse(exact_attachment('transmotivation','motion','trans-',e))
 def test_does_not_remove_the_already_formed_parent(self):
  for w,h,p in [('monovacancy','vacancy','mono-'),('metacurrency','currency','meta-'),('dispassion','passion','dis-')]:
   self.assertTrue(exact_attachment(w,h,p,f'From {p} + {h}.'))
  self.assertFalse(exact_attachment('monovacancy','vacant','mono-','From mono- + vacancy.'))

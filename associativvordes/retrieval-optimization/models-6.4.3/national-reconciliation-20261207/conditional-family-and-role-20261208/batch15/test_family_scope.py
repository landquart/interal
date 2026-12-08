import unittest
from queue_after import J,key,apply
class FamilyScope(unittest.TestCase):
 def test_same_physical_source_keeps_two_independent_family_roles(self):
  base=dict(language='en',reference='micromanufacturing\tnoun',source=['edition',2,0,'hash','id'],source_kind='primary',slot={'status':'undecided','holds':[]},prior_roles=[])
  fac=base|dict(family='et11:family:fac',census_key='a')
  manu=base|dict(family='et11:family:manu',census_key='b')
  self.assertNotEqual(key(fac),key(manu))
  p=fac|dict(status='documented_formation_admission_separate',membership_admitted=False,frequency_changed=False)
  left,langs=apply([J(fac),J(manu)],{key(fac):p})
  self.assertEqual(left,[J(manu)])
  self.assertEqual(langs,{'en':1})
  with self.assertRaises(ValueError):apply([J(fac),J(manu)],{key(manu):p})

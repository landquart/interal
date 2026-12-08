import json,unittest
from queue_after import apply,key
import apply_batch5
class Scopes(unittest.TestCase):
 def setUp(self):
  self.r=dict(language='en',family='f',reference='same\tnoun',source=['edition',123,0,'line','sense'],census_key='census-a',source_kind='primary',prior_roles=[],slot=dict(status='undecided',holds=[]))
  self.p={**self.r,'membership_admitted':False,'frequency_changed':False,'status':'documented_formation_admission_separate'}
  self.k=key(self.r)
 def line(self,r):
  return (json.dumps(r)+'\n').encode()
 def test_proof_keeps_other_sense(self):
  other={**self.r,'source':['edition',123,1,'line','other']}
  out,langs=apply([self.line(self.r),self.line(other)],{self.k:self.p})
  self.assertEqual((out,dict(langs)),([self.line(other)],{'en':1}))
 def test_duplicate_scope_rejected(self):
  with self.assertRaises(ValueError):apply([self.line(self.r)]*2,{self.k:self.p})
 def test_prior_scope_rejected(self):
  with self.assertRaises(ValueError):apply([self.line({**self.r,'prior_roles':['old']})],{self.k:self.p})
 def test_wrong_census_key_rejected(self):
  with self.assertRaises(ValueError):apply([self.line(self.r)],{self.k:{**self.p,'census_key':'different'}})
 def test_admission_rejected(self):
  with self.assertRaises(ValueError):apply([self.line(self.r)],{self.k:{**self.p,'membership_admitted':True}})
 def test_unmatched_rejected(self):
  with self.assertRaises(ValueError):apply([],{self.k:self.p})
 def test_direction_is_not_direct(self):
  self.assertTrue(apply_batch5.derived('ad-', 'stage643:model:ced:en:prefix:direction:ad'))
  self.assertFalse(apply_batch5.derived('ad-', 'stage643:model:ced:en:direct:root'))
 def test_root_only_is_not_a_derived_parent(self):
  self.assertFalse(apply_batch5.derived('root', 'stage643:model:ced:en:latin:ancestor'))

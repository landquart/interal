import json,unittest
from queue_relinked import apply,key
class RelinkGuards(unittest.TestCase):
 def setUp(self):
  self.old={'table':'stage643_v22_native_specific_formation','key':'k','scope_only':True}
  self.r=dict(language='de',family='f',reference='same\tnoun',source=['edition',123,0,'line','sense'],census_key='census-a',source_kind='primary',prior_roles=[self.old],slot=dict(status='undecided',holds=[]))
  self.p={**self.r,'old_documentary_record':self.old,'kind':'relinked_prior_documentary_proof_not_new_evidence','membership_admitted':False,'frequency_changed':False,'status':'documented_formation_admission_separate'}
  self.k=key(self.r)
 def line(self,x):return (json.dumps(x)+'\n').encode()
 def test_keeps_other_sense(self):
  other={**self.r,'source':['edition',123,1,'line','different']}
  out,langs=apply([self.line(self.r),self.line(other)],{self.k:self.p})
  self.assertEqual((out,dict(langs)),([self.line(other)],{'de':1}))
 def test_prior_proof_cannot_be_substituted(self):
  with self.assertRaises(ValueError):apply([self.line(self.r)],{self.k:{**self.p,'old_documentary_record':{'table':'another'}}})
 def test_protected_never_removed(self):
  with self.assertRaises(ValueError):apply([self.line({**self.r,'slot':{'status':'undecided','holds':['protected']}})],{self.k:self.p})
 def test_not_new_evidence(self):
  with self.assertRaises(ValueError):apply([self.line(self.r)],{self.k:{**self.p,'kind':'new_evidence'}})
 def test_not_membership_or_frequency(self):
  for mutation in ('membership_admitted','frequency_changed'):
   with self.assertRaises(ValueError):apply([self.line(self.r)],{self.k:{**self.p,mutation:True}})
if __name__=='__main__':unittest.main()

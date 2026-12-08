import unittest
from resolve import equation, rank_safe, scope_ok, derived
from queue_after import apply
class Guard(unittest.TestCase):
 def test_late_exact(self):
  self.assertEqual(equation('Grammar tree\nFrom bio- + distribution.','bio-','distribution'),'From bio- + distribution.')
  self.assertEqual(equation('From un- (“lack of”) + aggression.','un-','aggression'),'From un- (“lack of”) + aggression.')
 def test_competing_route(self):
  self.assertIsNone(equation('From re- + inspection.\nFrom reinspect + -ion.','re-','inspection'))
  self.assertIsNone(equation('From re- + inspect.','re-','inspection'))
  self.assertIsNone(equation('From re- + inspection or reinspect.','re-','inspection'))
 def test_first_component(self):
  self.assertTrue(derived('ad-','stage643:model:loc:en:prefix:direction:ad'))
  self.assertFalse(derived('direct','stage643:model:loc:en:direct:ad'))
 def test_preserve_ranks(self):
  self.assertTrue(rank_safe([],[],[],'m'))
  self.assertTrue(rank_safe([('m',1)],[('m',1)],[],'m'))
  for l,r,old in [([('x',1)],[('x',1)],[]),([],[],['old']),([('m',1)],[],[]),([('m',1)],[('m',2)],[]),([('m',1),('m',2)],[('m',1),('m',2)],[])]:
   self.assertFalse(rank_safe(l,r,old,'m'))
 def test_no_protected_or_extra_reading(self):
  s={'status':'undecided','holds':[]}; x={'slot':s,'prior_roles':[]}
  q={'slots':[s],'supplementary_slots':[],'all_prior_source_roles':[]}
  self.assertTrue(scope_ok(q,x,False))
  self.assertFalse(scope_ok(q,x,True))
  self.assertFalse(scope_ok(dict(q,slots=[s,s]),x,False))
  t={'status':'undecided','holds':['protected']}
  self.assertFalse(scope_ok(dict(q,slots=[t]),dict(x,slot=t),False))
 def test_queue_no_out_of_scope_proof(self):
  with self.assertRaises(ValueError): apply([],{1:{}})
if __name__=='__main__':unittest.main()

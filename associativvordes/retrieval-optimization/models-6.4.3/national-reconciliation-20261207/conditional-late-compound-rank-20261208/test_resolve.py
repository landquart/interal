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

class RankReceipt(unittest.TestCase):
 def test_deterministic_exact_routes(self):
  from pathlib import Path
  from reconcile import build, load_refresh, SCRIPT_SHA256
  root=Path(__file__).parent
  source=root/'../recover/pkg/v163/v163/integrate163.py'
  b=root/'../batch10/out-1.sqlite'; q=root/'../batch10/final-remaining.jsonl.gz'
  if not (source.exists() and b.exists() and q.exists()):self.skipTest('exact file inputs not available')
  r=load_refresh(source,SCRIPT_SHA256)
  proofs,changes,leaders=build(b,q,r)
  self.assertEqual(len(proofs),11)
  self.assertEqual(len(changes),24)
  self.assertEqual(len(leaders),0)
  counts={v:sum(p['rank_ledger']['operation']==v for p in proofs.values()) for v in ('move_live','restore_retired_comparison')}
  self.assertEqual(counts,{'move_live':6,'restore_retired_comparison':5})
  self.assertTrue(all(not p['frequency_changed'] and not p['membership_admitted'] for p in proofs.values()))

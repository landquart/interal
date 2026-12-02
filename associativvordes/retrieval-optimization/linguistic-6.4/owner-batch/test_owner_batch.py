"""Receipt and finite-scope regression tests; full database checks run in apply_batch_owner.py."""
import collections as C,csv,json,pathlib as P,unittest
from apply_batch_owner import YES,NO
R=P.Path(__file__).parent
class TestOwnerBatch(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.ledger=json.loads((R/'owner-batch-ledger.json').read_text());cls.receipt=json.loads((R/'receipt.json').read_text());cls.models=json.loads((R/'owner-batch-model-audit.json').read_text());cls.lex=json.loads((R/'owner-lexical-type.json').read_text())
  with (R/'owner-review-filled.tsv').open(encoding='utf-8-sig') as f:cls.rows=list(csv.DictReader(f,delimiter='\t'))
 def test_finite_scope(self):
  self.assertEqual(len(self.ledger),87);self.assertEqual(len({x['scope_id'] for x in self.ledger}),87);self.assertEqual(len({(x['family_id'],x['language'],x['lexeme_id'],x['sense_id']) for x in self.ledger}),87);self.assertEqual({x['scope_id'] for x in self.ledger},{r['ID'] for r in self.rows})
 def test_decisions(self):
  self.assertEqual(YES|NO,set(range(1,25)));self.assertFalse(YES&NO);self.assertEqual(C.Counter(x['status'] for x in self.ledger),{'eligible':78,'excluded':9});
  for x in self.ledger:self.assertEqual(x['status'],'eligible' if int(x['group'][1:]) in YES else 'excluded')
 def test_exclusion_scopes_and_types(self):
  self.assertEqual(self.lex['element'],'simular');self.assertEqual(self.lex['lexical_type'],'internationalism');self.assertEqual(set(self.lex['scope_ids']),{x['scope_id'] for x in self.ledger if x['group']=='Q14'});self.assertFalse(self.lex['other_readings_automatically_changed']);
  for g,f in [('Q08','mer'),('Q09','quis'),('Q20','dic')]:self.assertTrue(all(x['family_id']=='et11:family:'+f for x in self.ledger if x['group']==g))
 def test_models(self):
  self.assertEqual(len(self.models),68);self.assertEqual(C.Counter(x['status'] for x in self.models),{'owner_adjudicated_pool_open':62,'empty_after_owner_exclusion':4,'old_representative_excluded_pool_open':2});
  for x in self.models:self.assertIsNone(x['selected_membership']);self.assertEqual(x['old_active']-x['new_active'],len(x['owner_excluded']))
 def test_counts_and_unchanged_constraints(self):
  r=self.receipt;self.assertEqual(r['effective_decisions_after'],{'eligible':215,'excluded':93,'unresolved':11});self.assertEqual(r['candidate_pairs_unchanged'],5484693);self.assertEqual(sum(r['review_state'].values()),654);self.assertEqual(r['remaining_owner_questions'],0);self.assertEqual(r['experimental_memberships_after'],88);self.assertFalse(r['stage64_complete']);self.assertFalse(r['scientific_acceptance']);self.assertFalse(r['production_changed']);self.assertFalse(r['reference_changed']);self.assertTrue(r['integrity']);self.assertFalse(any(x['canonical_membership_id'] for x in self.ledger))
if __name__=='__main__':unittest.main()

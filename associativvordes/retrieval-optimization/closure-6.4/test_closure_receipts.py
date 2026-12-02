import gzip,json,pathlib as P,sqlite3,tempfile,unittest
from replay_scope_cache import build,sha,logical
from owner_scope import check_payload
R=P.Path(__file__).parent
class ClosureAudit(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.o=json.loads((R/'owner-decisions-published.json').read_text());cls.a=json.loads((R/'effective-receipt.json').read_text());cls.s=json.loads((R/'new-scope-receipt.json').read_text());cls.r=json.loads((R/'regression-receipt.json').read_text());cls.old=json.loads((R/'owner-receipt.json').read_text())
 def test_owner(self):
  self.assertEqual(check_payload(self.o),{'eligible':10,'excluded':6});self.assertEqual(self.a['owner_confirmed_memberships'],10);self.assertEqual(self.a['owner_exclusions'],6);self.assertEqual(sum(self.a['effective_decisions'].values()),219-3+16)
 def test_census(self):
  self.assertEqual(self.a['queries'],192);self.assertEqual(self.a['effective_pairs'],self.a['original_pairs']+self.s['pairs']);self.assertEqual(sum(x[2] for x in self.s['by_query_language']),self.s['pairs']);self.assertEqual(sum(self.a['archive_role_states'].values()),13240);self.assertEqual(sum(self.a['archival_model_states'].values()),4362);self.assertEqual(self.a['base_forms'],492)
 def test_replay(self):
  r=self.r;self.assertTrue(r['original_rows_exact_preserved']);self.assertTrue(r['reverse_duplicate_equivalent']);self.assertEqual(r['full_replay']['logical_sha256'],r['resumed_replay']['logical_sha256']);self.assertEqual(r['full_replay']['pairs'],self.s['pairs']);self.assertEqual(r['resumed_replay']['pairs'],self.s['pairs']);self.assertTrue(r['resumed_replay']['resumed']);self.assertEqual(r['all_candidate_pairs_enumerated'],self.a['effective_pairs']);self.assertEqual(r['all_query_language_slots'],192*6)
  for x in ('corrupt_checkpoint_rejected','corrupt_source_rejected','missing_source_rejected'):self.assertTrue(r[x])
 def test_frequency(self):
  self.assertEqual(self.a['frequency_sources'],23);self.assertEqual(self.a['frequency_source_rows'],8250110);self.assertLess(self.a['frequency_formula_max_abs_error'],1e-10);self.assertEqual(self.r['frequency_profile_regression']['compared'],8596);self.assertEqual(self.r['frequency_max_abs_error'],0);self.assertFalse(self.a['frequency_sense_certified'])
 def test_quality_gate(self):
  self.assertEqual(self.r['original_frozen_coverage'],{'development':{'hits':6292,'rows':7108},'internal_validation':{'hits':1552,'rows':1736}})
  self.assertFalse(self.a['stage64_complete']);self.assertFalse(self.a['independent_test_available']);self.assertFalse(self.r['independent_test_available']);self.assertFalse(self.a['production_changed']);self.assertFalse(self.a['reference_changed']);self.assertEqual(self.old['remaining_unresolved'],self.old['remaining_derivative_candidates']+self.old['remaining_base_classification']+self.old['remaining_role_unresolved'])
 def test_cache_fixture(self):
  # Synthetic transport fixture, not a linguistic source or gold label.
  with tempfile.TemporaryDirectory() as t:
   p=P.Path(t);q='stage64:owner-family:don';events=[{'query':q,'language':'en','word':'fixture','channel':ch,'witness':{'fixture':True}} for ch in ['formal','glemm','formal','owner_exact']]
   with gzip.open(p/'fixture.gz','wt') as f:
    for x in events:f.write(json.dumps(x)+'\n')
   h=sha(p/'fixture.gz');r=build(p/'fixture.gz',h,p/'cache.sqlite',interrupt_at=2,batch_size=1);self.assertEqual(r['state'],'interrupted');self.assertFalse((p/'cache.sqlite').exists());b=build(p/'fixture.gz',h,p/'cache.sqlite');self.assertEqual(b['pairs'],1)
   with sqlite3.connect(p/'cache.sqlite') as d:self.assertEqual(d.execute('select mask from proposal').fetchone(),(49,));self.assertEqual(logical(d),b['logical_sha256'])
   self.assertEqual(build(p/'fixture.gz',h,p/'cache.sqlite')['state'],'already_complete')
   with self.assertRaises(ValueError):build(p/'fixture.gz','0'*64,p/'bad.sqlite')
   self.assertFalse((p/'bad.sqlite').exists())
if __name__=='__main__':unittest.main()

import json, pathlib, unittest, gzip, hashlib, sqlite3, os
R=pathlib.Path(__file__).parent
# The CI checkout contains small receipts; local mode also audits frozen files.
def read(p):return json.loads((R/p).read_text())
class Receipts(unittest.TestCase):
 def test_counts(self):
  a=read('final/freeze-final.json');e=read('final/evaluation.json');d=e['splits']['development']['counts'];v=e['splits']['internal_validation']['counts'];self.assertEqual((d['total'],d['baseline'],d['retrieved']),(7108,931,6292));self.assertEqual((v['total'],v['baseline'],v['retrieved']),(1736,187,1552));self.assertEqual(v['retrieved'],v['symmetric']);self.assertEqual(a['total_candidate_pairs'],a['symmetric_candidate_pairs']+a['development_only_pairs']);self.assertEqual(a['database_sha256'],e['freeze_sha256']);self.assertEqual(e['benchmark']['enumerated_pairs'],a['symmetric_candidate_pairs']);self.assertTrue(a['prior_decisions_preserved']);self.assertTrue(a['original_masks_preserved'])
 def test_policy(self):
  e=read('final/evaluation.json');r=read('final/evidence-review.json');a=read('final/freeze-final.json');self.assertEqual(e['old_decisions'],{'eligible':127,'excluded':78,'unresolved':14});self.assertEqual(a['working_memberships_preserved'],3);self.assertEqual(sum(r['remaining'].values()),816);self.assertEqual(r['new_canonical_memberships'],0);self.assertFalse(e['independent_gold']);self.assertFalse(a['production_changed']);self.assertFalse(r['reference_changed']);self.assertFalse(r['control_used_for_tuning'])
 def test_frequency(self):
  r=read('frequency-final/receipt.json');e=read('final/evaluation.json')['frequency'];self.assertEqual(r['source_count'],23);self.assertEqual(r['raw_rows'],8250110);self.assertEqual(sum(r['by_source'].values()),8250110);self.assertEqual(r['source_weights'],{'subtitles':.30,'normative':.30,'web':.30,'mixed':.10});self.assertTrue(r['formula_unchanged']);self.assertFalse(e['sense_ipm_certified']);self.assertLess(e['max_formula_error'],1e-10)
 def test_local_files(self):
  if not (R/'final/retrieval-final.sqlite').exists():self.skipTest('source data distributed separately; receipt-only CI')
  for p,expected in [('final/retrieval-final.sqlite',read('final/freeze-final.json')['database_sha256']),('frequency-final/frequency.sqlite',read('frequency-final/receipt.json')['db_sha256'])]:
   if (R/p).exists():
    with (R/p).open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),expected)
  with sqlite3.connect((R/'final/retrieval-final.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:
   self.assertEqual(d.execute('select count(*) from proposal').fetchone()[0],5466255);self.assertEqual(d.execute('select count(*) from query').fetchone()[0],189);self.assertEqual(d.execute('select count(*) from catalog_decision').fetchone()[0],219)
if __name__=='__main__':unittest.main()

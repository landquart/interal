import gzip,json,hashlib,unittest,collections
from pathlib import Path
ROOT=Path(__file__).parent
if not (ROOT/'resolution-ledger.jsonl.gz').exists():ROOT=ROOT/'resolved-58-5'
def rows(n):
 with gzip.open(ROOT/n,'rt') as f:return [json.loads(l) for l in f]
class Resolve58(unittest.TestCase):
 def test_exact_census(self):
  r=rows('resolution-ledger.jsonl.gz');p=rows('exact-packet.jsonl.gz');q=rows('remaining-58.jsonl.gz');a=json.loads((ROOT/'receipt.json').read_text());self.assertEqual(len({x['scope'] for x in r}),58);self.assertEqual(len(p),22);self.assertEqual(len(q),25);self.assertEqual({x['scope'] for x in p},{x['scope'] for x in r if x['binding_applied']});self.assertTrue(all(not x['protected'] and x['first_component_proven'] and not x['frequency_transferred'] for x in p));self.assertEqual(dict(collections.Counter(x['status'] for x in r)),a['scope_counts']);self.assertFalse(a['stage_completed'])
 def test_frozen_records(self):
  for x in rows('resolution-ledger.jsonl.gz'):
   for k in ('scope','lexeme','sense','family','language','word'):
    self.assertEqual(x['previous'][k],x['current'][k]);
   if x['binding_applied']:self.assertEqual(len(x['current']['model_choices']),1)
 def test_f_only(self):
  r=rows('F-only-representatives.jsonl.gz');self.assertEqual(len(r),3710)
  for x in r:
   cs=x['documented_candidates'];floor=max((v['F'][0] for v in cs),default=0);p=sorted(v['lexeme'] for v in cs if v['F'][1]>=floor);self.assertEqual(p,x['possible_documented_representatives']);self.assertEqual(p[0] if len(p)==1 else None,x['documented_representative']);self.assertFalse(x['coverage_complete'])
  self.assertEqual(sum(bool(x['documented_representative']) for x in r),2038);self.assertEqual(sum(bool(x['strict_representative_within_documented_and_recorded_residual_pool']) for x in r),1703)
 def test_hashes(self):
  a=json.loads((ROOT/'receipt.json').read_text());
  for p,k in [('exact-packet.jsonl.gz','packet_sha256'),('resolution-ledger.jsonl.gz','ledger_sha256'),('model-review.jsonl.gz','review_sha256'),('F-only-representatives.jsonl.gz','rank_sha256'),('F-only-scenarios.jsonl.gz','scenario_sha256')]:self.assertEqual(hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),a[k])
 def test_protected_scenarios(self):
  r=rows('resolution-ledger.jsonl.gz');s=rows('F-only-scenarios.jsonl.gz');ids={x['scope'] for x in r if x['binding_applied']};self.assertTrue(all(x['conditional_only'] and not ids.intersection(y['scope'] for y in x['assignments']) for x in s))
if __name__=='__main__':unittest.main()

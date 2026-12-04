import json,pathlib,unittest
from reconcile_stage642_gate_v2 import normloc,loc4,REVIEWS
P=pathlib.Path(__file__).parent
class GateV2(unittest.TestCase):
 def test_source_sha(self):
  x={'language':'es','line':2,'raw_sha256':'b'*64,'source_sha256':'a'*64}
  self.assertEqual(normloc(x),('es','a'*64,2,'b'*64))
 def test_pin(self):
  x={'language':'es','line':2,'raw_sha256':'b'*64,'pin':'a'*64}
  self.assertEqual(normloc(x),('es','a'*64,2,'b'*64))
 def test_conflict(self):
  x={'language':'es','line':2,'raw_sha256':'b'*64,'pin':'a'*64,'source_sha256':'c'*64}
  self.assertIsNone(normloc(x))
 def test_invalid(self):
  self.assertIsNone(normloc({'language':'es','line':0,'raw_sha256':'b'*64,'pin':'a'*64}));self.assertIsNone(normloc({'language':'es','line':1,'raw_sha256':'b'*63,'pin':'a'*64}));self.assertIsNone(loc4(['es',None,1,'b'*64,0]))
 def test_unique_exact_review(self):self.assertEqual(len({x[0] for x in REVIEWS}),len(REVIEWS))
 def test_delta(self):
  p=P/'stage642-gate-v2-delta.json'
  if not p.exists():p=P/'handoff'/'stage642-gate-v2-delta.json'
  d=json.loads(p.read_text());self.assertEqual(len(d['memberships']),18);self.assertEqual(len(d['prior_gate_crosswalk']),423);self.assertEqual(len({(r['query'],r['language'],r['word']) for r in d['prior_gate_crosswalk']}),423);self.assertEqual(sum(bool(x['links']) for x in d['prior_gate_crosswalk']),217)
  for x in d['memberships']:
   self.assertIsNone(x['canonical_id']);self.assertEqual(x['frequency_state'],'unassessed');self.assertEqual(x['model_state'],'unassessed');self.assertFalse(x['production']);self.assertTrue(x['id'].startswith('et11:membership:'))
  for r in d['prior_gate_crosswalk']:
   self.assertTrue(r['remaining_senses_not_certified']);self.assertTrue(all(x['membership_id'] and x['sense_id'] for x in r['links']))
if __name__=='__main__':unittest.main()

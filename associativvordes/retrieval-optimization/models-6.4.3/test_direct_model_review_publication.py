"""Verify the published F-only model review without the external SQLite."""
import gzip, hashlib, json, unittest
from pathlib import Path
ROOT=Path(__file__).parent/'direct-model-review-20261206'
def rows(n):
    with gzip.open(ROOT/n,'rt',encoding='utf8') as f:
        return [json.loads(l) for l in f]
class TestDirectPublication(unittest.TestCase):
    def test_hashes(self):
        manifest=json.loads((ROOT/'publication.json').read_text())
        self.assertFalse(manifest['stage_completed'])
        for name,meta in manifest['files'].items():
            data=(ROOT/name).read_bytes()
            self.assertEqual(len(data),meta['bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),meta['sha256'])
            if name.endswith('.py'): compile(data,name,'exec')
    def test_review(self):
        r=rows('model-review.jsonl.gz')
        self.assertEqual(len({x['scope'] for x in r}),86)
        self.assertEqual(sum(x['status']=='documented_binding_applied' for x in r),3)
        self.assertTrue(all(x['membership_unchanged'] and x['source_IPM_unchanged'] for x in r))
        self.assertEqual(len(rows('F-only-scenarios.jsonl.gz')),94)
    def test_rank(self):
        r=rows('F-only-representatives.jsonl.gz')
        self.assertEqual(len(r),3695)
        for x in r:
            cs={v['lexeme']:v['F'] for v in x['documented_candidates']}
            possible=sorted(k for k,v in cs.items() if v[1]>=max(z[0] for z in cs.values())) if cs else []
            self.assertEqual(possible,x['possible_documented_representatives'])
            self.assertEqual(possible[0] if len(possible)==1 else None,x['documented_representative'])
        self.assertEqual(sum(bool(x['documented_representative']) for x in r),2026)
        self.assertEqual(sum(bool(x['strict_representative_within_documented_and_recorded_residual_pool']) for x in r),1703)
        receipt=json.loads((ROOT/'receipt.json').read_text())
        self.assertFalse(receipt['A_P_top5_used'])
        self.assertFalse(receipt['stage_completed'])
if __name__=='__main__': unittest.main()

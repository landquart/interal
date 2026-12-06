"""Static checkpoints and fail-closed provenance checks for CI."""
import gzip, hashlib, json, unittest
from pathlib import Path
from restore_stage643_locked_projection import LOCK, read_batch
from model_frequency_proof_gate import select

CONTAINER=Path(__file__).parent/'closeout-replay-20261206'
class VerifiedCloseoutCheckpoint(unittest.TestCase):
    def test_packets_are_pinned_disjoint_scope_specific(self):
        r=json.loads((CONTAINER/'applied-receipt.json').read_text())
        paths=sorted(CONTAINER.glob('*delta.jsonl.gz'))+[CONTAINER/'direct-base-reviewed.jsonl.gz']
        split_files=['exact-graph-es-branches-delta.jsonl.gz','exact-es-repeated-source-delta.jsonl.gz']
        split_paths={name:sorted(CONTAINER.glob(name+'.part-*')) for name in split_files}
        bodies=[p.read_bytes() for p in paths if not split_paths.get(p.name)]
        bodies += [b''.join(p.read_bytes() for p in group) for group in split_paths.values() if group]
        by_scope={}
        hashes=[]
        for raw in bodies:
            hashes.append(hashlib.sha256(raw).hexdigest())
            for ln in gzip.decompress(raw).splitlines():
                x=json.loads(ln)
                self.assertNotIn(x['scope'], by_scope)
                self.assertEqual(x['scope'],x['id'])
                self.assertTrue(x['first_component_proven'])
                self.assertFalse(any(x[k] for k in ('protected','membership_changed','frequency_transferred')))
                by_scope[x['scope']]=x
        self.assertEqual(sorted(hashes),r['applied_packets'])
        self.assertEqual(sorted(by_scope),r['new_scope_ids'])
        self.assertEqual(len(by_scope),r['new_bindings'])
    def test_baseline_packets_are_valid(self):
        items=list(LOCK)[2:]
        self.assertEqual([len(read_batch(CONTAINER.parent/x)) for x in items],[274,66,23,213,39])
    def test_finite_leaders_are_not_global(self):
        r=json.loads((CONTAINER/'rank-receipt.json').read_text())
        c=r['counts']
        self.assertEqual(c['globally_certified'],0)
        self.assertLessEqual(c['captured_finite_winners'],c['admitted_finite_winners'])
        self.assertLessEqual(c['admitted_finite_winners'],c['documented_winners'])
        self.assertEqual(c['models_with_A_evidence'],0)
        self.assertEqual(c['finite_models_excluded_from_top5'],0)
        self.assertEqual(hashlib.sha256((CONTAINER/'heritage-scenarios.json').read_bytes()).hexdigest(),r['output_sha256']['heritage-rank-scenarios.json'])
    def test_equal_frequency_does_not_close_competition(self):
        def row(i,lo,hi,t):
            return dict(scope=i,lexeme=i,model='m',F=[lo,hi],confirmed_membership=True,
                        first_component_proven=True,exact_lexeme_frequency=t,excluded=False)
        self.assertIsNone(select('m',[row('a',10,20,True),row('b',0,10,False)],True)['representative_lexeme'])
        self.assertEqual(select('m',[row('a',10,20,True),row('b',0,9.99,False)],True)['representative_lexeme'],'a')
if __name__=='__main__':unittest.main()

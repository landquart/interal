"""Regression cases for finite bounds and pinned 6.4.3 audited artifacts."""
from pathlib import Path
import math, json, os, unittest
from automatic_frequency import p_bounds, top_five_bounds
from model_frequency_proof_gate import select
from rank_closeout_frequency import rows

def item(i,iv,typed=True):
    return dict(scope=i,lexeme=i,model='m',F=iv,confirmed_membership=True,
                first_component_proven=True,exact_lexeme_frequency=typed,excluded=False)

class RankProofs(unittest.TestCase):
    def test_equal_frequency_is_never_pruned(self):
        rows=[item('a',[10,20]),item('b',[0,10],False)]
        self.assertIsNone(select('m',rows,True)['representative_lexeme'])
        rows[1]['F'][1]=9.99
        self.assertEqual(select('m',rows,True)['representative_lexeme'],'a')
        self.assertIsNone(select('m',rows,False)['representative_lexeme'])
    def test_five_certificates_needed_for_pruning(self):
        A={i:[20,40] for i in 'abcde'}
        self.assertFalse(top_five_bounds(dict(A,z=[0,19]))['z']['possible_top5'])
        self.assertTrue(top_five_bounds(dict(A,z=[0,20]))['z']['possible_top5'])
        A.pop('e')
        self.assertTrue(top_five_bounds(dict(A,z=[0,19]))['z']['possible_top5'])
    def test_missing_association_gives_a_zero_lower_bound_not_point_zero(self):
        self.assertEqual(p_bounds([10,25],[0,100]),[0,25])
    @unittest.skipUnless(os.environ.get('STAGE643_RANK_OUT'),'pinned audited output not requested')
    def test_pinned_rank_artifacts(self):
        root=Path(os.environ['STAGE643_RANK_OUT'])
        doc=json.loads((root/'heritage-rank-scenarios.json').read_text())
        self.assertEqual(len(doc['preferred']),2);self.assertEqual(len(doc['alternative']),1)
        good=next(x for x in doc['preferred'] if x['model'].endswith(':hereditare'))
        self.assertEqual(good['admitted_finite_winner'],'et11:lexeme:5304')
        self.assertIsNone(doc['alternative'][0]['admitted_finite_winner'])
        self.assertEqual(doc['thll_verbal_route'],doc['alternative'])
        self.assertGreater(good['finite_F'][0],30.8)
        self.assertFalse(any(x['global_certified'] for x in rows(root/'model-audit.jsonl.gz')))
        for rr in rows(root/'model-audit.jsonl.gz'):
            floor=rr['finite_F'][0]
            self.assertTrue(all(bounded==(cap<floor) for _,cap,bounded in rr['residual']))
            self.assertTrue(all(cap<floor for _,cap in rr['outside_bounded']))
            self.assertTrue(all(cap>=floor for _,cap in rr['outside_open']))
    @unittest.skipUnless(os.environ.get('STAGE643_RANK_OUT'),'pinned audited output not requested')
    def test_partial_documentary_frontier_cannot_certify_capture(self):
        root=Path(os.environ['STAGE643_RANK_OUT'])
        overlay=root.parent/'documentary-outside.jsonl.gz'
        if not overlay.exists(): self.skipTest('partial frontier absent from this historical replay')
        input_rows=list(rows(overlay))
        ids={r['model'] for r in input_rows}
        self.assertEqual(len(ids),len(input_rows))
        self.assertTrue(all(r['finite_documentary_only'] and r['global_candidate_inventory_closed'] is False for r in input_rows))
        out=[r for r in rows(root/'model-audit.jsonl.gz') if r['model'] in ids]
        self.assertEqual(len(out),len(ids))
        self.assertFalse(any(r['captured_finite_winner'] or r['global_certified'] for r in out))
        self.assertEqual(sum(len(r['outside_bounded'])+len(r['outside_open']) for r in out),
                         676)
if __name__=='__main__':unittest.main()

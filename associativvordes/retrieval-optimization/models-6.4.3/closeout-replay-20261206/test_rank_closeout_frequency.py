"""Regression cases for finite bounds and pinned 6.4.3 audited artifacts."""
from pathlib import Path
import math, json, os, unittest
from automatic_frequency import p_bounds, top_five_bounds
from model_frequency_proof_gate import select
from rank_closeout_frequency import rows

def item(i,iv,typed=True):
    return dict(scope=i,lexeme=i,model='m',F=iv,confirmed_membership=True,
                first_component_proven=True,exact_lexeme_frequency=typed,excluded=False)


class ApprovedLegacySpellingBounds(unittest.TestCase):
    def test_exact_spelling_monotone_and_named_scopes_unchanged(self):
        from rank_closeout_frequency import legacy_literal_upper
        c={('es','escriturario'):15.5}
        self.assertEqual(legacy_literal_upper('newer_open','es',{'word':'escriturario'},c),15.5)
        self.assertEqual(legacy_literal_upper('outside_open','es',{'word':'escriturario','upper_F':9},c),9)
        self.assertEqual(legacy_literal_upper('archive_open','es',{'word':'escriturario'},c),100)
        self.assertEqual(legacy_literal_upper('newer_open','es',{'word':'escriturario','scope':'archive:one'},c),100)
        self.assertEqual(legacy_literal_upper('newer_open','fr',{'word':'escriturario'},c),100)
        self.assertEqual(legacy_literal_upper('newer_open','es',{'word':'Escriturario'},c),100)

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
        self.assertEqual(sum('\t' not in k for r in out for k,_ in r['outside_bounded']+r['outside_open']),
                         676)
    @unittest.skipUnless(os.environ.get('STAGE643_RANK_OUT'),'pinned audited output not requested')
    def test_exact_partial_ceilings_never_cover_a_missing_reading(self):
        from copy import deepcopy
        from rank_closeout_frequency import read, digest
        from read_conditional_documentary_ceilings import verify_documentary_ceilings
        rank=Path(os.environ['STAGE643_RANK_OUT'])
        data=json.loads((rank/'receipt.json').read_text())
        if 'documentary_ceilings' not in data['inputs']: self.skipTest('new ceiling proof not used in historical replay')
        packet=Path(__file__).parent/'documentary-exact-spelling-ceilings.jsonl.gz'
        self.assertEqual(digest(packet),data['inputs']['documentary_ceilings'])
        outside={x['model']:x for x in rows(rank.parent/'documentary-outside.jsonl.gz')}
        proofs=list(rows(packet))
        db=read(rank.parent/'index.sqlite')
        self.assertEqual(len(verify_documentary_ceilings(db,outside,set(outside),proofs)),len(proofs))
        bad=deepcopy(proofs[0]); bad['observations'][0]['POS']='unrelated'
        with self.assertRaises(ValueError): verify_documentary_ceilings(db,outside,set(outside),[bad])
        bad=deepcopy(proofs[0]); bad['capture_added']=True
        with self.assertRaises(ValueError): verify_documentary_ceilings(db,outside,set(outside),[bad])
        db.close()
        self.assertEqual(data['counts']['partial_documentary_recomputed_ceilings'],len(proofs))
        self.assertGreaterEqual(data['counts']['partial_documentary_new_strict_bounds'],29)
        self.assertEqual(data['counts']['globally_certified'],0)
    @unittest.skipUnless(os.environ.get('STAGE643_RANK_OUT'),'pinned audited output not requested')
    def test_expanded_source_inventories_do_not_reuse_legacy_captures(self):
        root=Path(os.environ['STAGE643_RANK_OUT'])
        doc=json.loads((root/'receipt.json').read_text())
        if 'extended_outside' not in doc['inputs']: self.skipTest('historical replay without four-lane input')
        ext={r['model'] for r in rows(root.parent/'extended-outside.jsonl.gz')}
        computed={r['model']:r for r in rows(root/'model-audit.jsonl.gz') if r['model'] in ext}
        self.assertEqual(len(ext),1155)
        self.assertEqual(set(computed),ext)
        self.assertFalse(any(r['captured_finite_winner'] or r['global_certified'] for r in computed.values()))
        source_rows=list(rows(root.parent/'extended-outside.jsonl.gz'))
        self.assertEqual(sum(r['invalidate_legacy_captured_finite_claim'] for r in source_rows),426)
        self.assertEqual(doc['counts']['extended_legacy_capture_inventories_invalidated'],425)
        self.assertEqual(doc['counts']['extended_documentary_bounded']+doc['counts']['extended_documentary_open']+doc['counts'].get('exact_outside_grammatical_aliases_not_competing',0),5438)
        if 'extended_ceilings' in doc['inputs']:
            self.assertEqual(doc['counts']['extended_corpus_recomputed_ceilings'],1742)
            self.assertGreaterEqual(doc['counts']['extended_corpus_new_strict_bounds'],94)
    @unittest.skipUnless(os.environ.get('STAGE643_RANK_OUT'),'pinned audited output not requested')
    def test_inherited_scopes_are_rank_ineligible_but_retained_in_catalog(self):
        root=Path(os.environ['STAGE643_RANK_OUT'])
        doc=json.loads((root/'receipt.json').read_text())
        if 'inherited_role_gate' not in doc['inputs']: self.skipTest('historical replay without reviewed inherited-role gate')
        gated=set(doc['reviewed_inherited_base_non_derivative_scopes'])
        hold='s642:membership:7734a089cadf558ca74ada6cebce5d91ecdcb4385a6ba114dc4679a0b2174287'
        rolled = 'a7e53170853cc621cbf156b502a3df197b88b50e998907e49457c1d01cf83c5b'
        strict = 's642:membership:'+rolled
        expected = 43 if strict in gated else 39
        italian='s642:membership:d7accf21b1ace684b995eaa90f6cddb21c0247241c5877cc2f36ee3abf951203'
        if italian in gated:
            self.assertEqual(expected,43)
            expected+=1
        exact_negarse='s642:membership:bd2a85fb8ab53f3e426e67b13e4c1b33d4da0eda1c4bbe13c119cf0b2aeafc77'
        if exact_negarse in gated:
            self.assertEqual(expected,44)
            expected+=1
        exact_ponerla='s642:membership:81f1915935c20566412a67eae62e6451066b53dfa87d0be2ff1e0361b99fafff'
        if doc['inputs']['inherited_role_gate']=='62dc689dff275b9de27a20098af9d549160bd96dc72a80ee52ea6883e5fe2f36':
            self.assertIn(exact_ponerla,gated)
            self.assertEqual(expected,45)
            expected+=1
        else:
            self.assertNotIn(exact_ponerla,gated)
        self.assertEqual(len(gated),expected)
        if expected>=43:
            self.assertEqual({x.split(':')[-1][:8] for x in gated if x.split(':')[-1][:8] in
                              {'a7e53170','882ac5e3','b74ff275','d55d2c38'}},
                             {'a7e53170','882ac5e3','b74ff275','d55d2c38'})
            self.assertNotIn('s642:membership:dffebc4554735699c3282518cb06c82a8b2eb48a214f187904a1d861f628fe51',gated)
        self.assertIn('et11:membership:8369',gated)
        self.assertNotIn(hold,gated)
        self.assertTrue(gated<={r['id'] for r in rows(root.parent/'remaining.jsonl.gz')})
        current={r['scope']:r for r in rows(root.parent/'plan/work.jsonl.gz')}
        self.assertTrue(all(current[i]['retained_for_full_index'] and current[i]['membership_admitted_to_experiment'] for i in gated))
        self.assertTrue(all(current[i]['possible_top_five_effect']=='not_a_derivative_competitor' for i in gated))
        self.assertNotEqual(current[hold]['possible_top_five_effect'],'not_a_derivative_competitor')
        self.assertEqual(doc['counts']['reviewed_base_membership_mutations'],0)
        self.assertEqual(doc['counts']['globally_certified'],0)
if __name__=='__main__':unittest.main()

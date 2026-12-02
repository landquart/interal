import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest
from inventory_model_frequency_scopes import rank_bounds
from model_frequency_proof_gate import current_template_status,select
from review_frequency_model_frontier import recalc

HERE=Path(__file__).parent
class ModelProof(unittest.TestCase):
    def row(self,id,lexeme,f,**k):
        return {"scope":id,"lexeme":lexeme,"F":f,"model":"root:test","confirmed_membership":True,
          "first_component_proven":True,"exact_lexeme_frequency":True,"excluded":False,**k}
    def test_late_equivalence_not_first_model(self):
        self.assertEqual(current_template_status("From Late Latin flexibilitas. Equivalent to flex + -ibility.",True,False),
                         "modern_reanalysis_needs_historical_branch")
        self.assertEqual(current_template_status("From Late Latin...",True,True),"directed_history_controls_component")
        self.assertEqual(current_template_status("From text + book.",True,False),"direct_current_formation_not_automatically_first")
    def test_dominance_uses_intervals_and_blocks_ties(self):
        v=[self.row("a1","a",[20,25]),self.row("b1","b",[5,19])]
        self.assertEqual(select("root:test",v,True)["representative_scope"],"a1")
        self.assertIsNone(select("root:test",v,False)["representative_scope"])
        v[1]["F"]=[5,20]
        self.assertIsNone(select("root:test",v,True)["representative_scope"])
    def test_same_lexeme_not_doubled(self):
        v=[self.row("a1","a",[20,25]),self.row("a2","a",[20,25]),self.row("b1","b",[5,19])]
        r=select("root:test",v,True)
        self.assertEqual(r["representative_lexeme"],"a")
        self.assertIsNone(r["representative_scope"])
        self.assertEqual(r["archived_scopes_retained"],["a1","a2","b1"])
    def test_open_or_unproved_competitor_is_not_dropped(self):
        v=[self.row("a1","a",[20,25]),self.row("b1","b",[0,30],exact_lexeme_frequency=False)]
        self.assertEqual(select("root:test",v,True)["open_competitors"],["b1"])
        self.assertIsNone(select("root:test",v,True)["representative_lexeme"])
    def test_none_is_not_zero_and_source_category_formula(self):
        cfg={"norm":{"category":"normative"},"web":{"category":"web"}}
        f,ipm=recalc([{"source":"norm","ipm":[1,1]},{"source":"web","ipm":[0,None]}],cfg)
        self.assertEqual(ipm,[.5,None]);self.assertGreater(f[1],50);self.assertGreater(f[0],0)
    def test_input_freeze_and_no_assignment_by_spelling(self):
        j=lambda path:json.loads((HERE/path).read_text())
        a=j("scope-intake-receipt.json")
        self.assertEqual(a["pools"],4362)
        self.assertEqual(a["archived_pool_sizes"],{"empty":7,"single":2182,"multiple":2173})
        self.assertEqual(a["spelling_frequency_profile_count"],12230)
        self.assertEqual(a["archive_candidate_scopes"],8224)
        self.assertFalse(a["production_changed"])
        r=j("raw-frequency-replay-receipt.json")
        self.assertEqual(r["raw_rows"],8250110)
        self.assertEqual(r["numeric_or_byte_comparison_mismatches"],0)
        p=j("corpus-pos-recovery-receipt.json")
        self.assertEqual(p["verified_prior_positive_allocations"],21)
        self.assertEqual(sum(n for _,s,n in p["source_observations_by_language"] if s=="narrower_pos_stratum_without_lexeme_identity"),307)
    def test_actual_formation_cases_preserve_open_pools(self):
        raw=gzip.decompress((HERE/"reviewed-first-model-formations-13.jsonl.gz").read_bytes())
        r=json.loads((HERE/"reviewed-first-model-formations-receipt.json").read_text())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        x={a["word"]:a for a in map(json.loads,raw.splitlines())}
        self.assertEqual(x["flexibility"]["first_documented_component"],"-ibil(is)")
        self.assertIsNone(x["scribble"]["first_documented_component"])
        self.assertTrue(all(not a["pool_closed"] and not a["representative_selected"] for a in x.values()))

    def test_dlex_v2_atomic_source_reconciliation(self):
        p=json.loads((HERE/"dlex-v2/dlex-tagged-lemma-pos-receipt.json").read_text())
        self.assertEqual(p["release_version"],2)
        self.assertEqual(p["archive_scope_rows"],882)
        self.assertEqual(p["by_reconciliation"]["verified_exact_case_lemma_all_counts_in_requested_pos"],776)
        self.assertEqual(p["by_reconciliation"]["verified_exact_case_with_narrower_requested_pos"],32)
        self.assertEqual(p["total_typed_rows"],2732349)
        f=json.loads((HERE/"german-exact-case-model-receipt.json").read_text())
        self.assertEqual(f["exact_lexical_allocations"],5)
        self.assertTrue(all(x["final_representative"] is None for x in f["model_pool_observations"].values()))
    def test_interval_dominance_in_exact_french_re_model(self):
        r=json.loads((HERE/"fr-strig-re-prefix-model-receipt.json").read_text())
        stream=gzip.decompress((HERE/"fr-strig-re-prefix-model-profiles.jsonl.gz").read_bytes())
        self.assertEqual(sha256(stream).hexdigest(),r["output_scope_sha256"])
        f={x["word"]:x["F"] for x in map(json.loads,stream.splitlines())}
        self.assertGreater(f["restriction"][0],f["restrictif"][1])
        self.assertLess(f["restriction"][0],f["restreindre"][1])
        self.assertEqual(r["exact_remaining_contenders"],["restreindre","restriction"])
        self.assertIsNone(r["final_representative"])
        z=json.loads((HERE/"fr-regul-ment-model-receipt.json").read_text())
        self.assertFalse(z["frontier_is_complete"])
        self.assertIsNone(z["final_global_representative"])
    def test_later_derivation_audit_does_not_propagate_without_evidence(self):
        common=json.loads((HERE/"reviewed-corroborated-formations-receipt.json").read_text())
        self.assertEqual(common["states"],{"documented_first_component_on_exact_archival_scope":12,
                         "historical_step_or_lexical_scope_open":6})
        r=json.loads((HERE/"documented-later-model-derivations-receipt.json").read_text())
        self.assertEqual(sum(r["direct_edge_audit"].values()),8224)
        self.assertEqual(r["direct_edge_audit"]["surface_equivalence_does_not_establish_derivational_order"],106)
        self.assertEqual(r["verified_seed_scope_count"],29)
        p=json.loads((HERE/"lexique-book-pos-receipt.json").read_text())
        self.assertEqual(p["archive_scopes"],1279)
        self.assertEqual(p["state_counts"]["narrower_book_pos_stratum"],150)

if __name__=="__main__":
    unittest.main()

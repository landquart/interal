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

if __name__=="__main__":
    unittest.main()

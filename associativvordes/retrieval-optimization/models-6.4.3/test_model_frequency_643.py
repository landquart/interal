import gzip
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest
from test_saved_documentary_route_lookup import RouteLookupProof
from inventory_model_frequency_scopes import rank_bounds
from model_frequency_proof_gate import current_template_status,select
from recover_sharoff_ru_pos_strata import SOURCES,allocate,rounded_ipm
from decimal import Decimal
from assemble_exact_model_evidence import frequency_hull
from reopen_classical_model_chains import stated_parents
from certify_classical_first_formations import candidates,normalize_rule,RULES
from review_frequency_model_frontier import recalc

HERE=Path(__file__).parent

def generated_rows(label):
    return [json.loads(line) for line in gzip.decompress((HERE/(label+".jsonl.gz")).read_bytes()).splitlines()]

class ModelProof(unittest.TestCase):
    def row(self,id,lexeme,f,**k):
        return {"scope":id,"lexeme":lexeme,"F":f,"model":"root:test","confirmed_membership":True,
          "first_component_proven":True,"exact_lexeme_frequency":True,"excluded":False,**k}
    def test_gcide_exact_english_same_ancestral_model(self):
        x=gzip.decompress((HERE/"english-gcide-attested-first-models.jsonl.gz").read_bytes())
        r=json.loads((HERE/"english-gcide-attested-first-models-receipt.json").read_text())
        self.assertEqual(sha256(x).hexdigest(),r["output_sha256"])
        v={a["word"]:a for a in map(json.loads,x.splitlines())}
        self.assertEqual((len(v),r["distinct_models"]),(81,74))
        self.assertEqual(v["extension"]["stable_model"],v["extensive"]["stable_model"])
        self.assertNotEqual(v["attention"]["stable_model"],v["intention"]["stable_model"])
        self.assertNotEqual(v["natural"]["stable_model"],v["nation"]["stable_model"])
        self.assertEqual(v["natural"]["first_component"],"-tura")
        self.assertEqual(v["alternation"]["stable_model"],v["alternate"]["stable_model"])
        self.assertEqual(v["modulation"]["stable_model"],v["modulate"]["stable_model"])
        self.assertEqual(v["sonority"]["stable_model"],v["sonorous"]["stable_model"])
        self.assertNotIn("auditory",v)  # directly documented donor, competing first-formation analysis
        self.assertNotIn("immortal",v)  # the lexical negative prefix is a separate model

        self.assertNotIn("model",v)  # archived English VERB; found historical route was for the noun
        self.assertNotIn("structure",v)
        self.assertTrue(all(not a["normative_membership_changed"] and not a["model_pool_closed"] for a in v.values()))
    def test_gcide_head_census_is_not_reading_approval(self):
        x=gzip.decompress((HERE/"english-gcide-exact-historical-cues.jsonl.gz").read_bytes())
        r=json.loads((HERE/"english-gcide-exact-historical-cues-receipt.json").read_text())
        self.assertEqual(sha256(x).hexdigest(),r["output_sha256"])
        self.assertEqual(r["metrics"]["exact_historical_head_candidate_scopes"],1312)
        self.assertTrue(all(not a["new_model_key_assigned"] for a in map(json.loads,x.splitlines())))
    def test_bnc_gcide_recheck_disallows_numeric_only_transfer(self):
        a="bnc-gcide-priority-contributor-replay"
        v=json.loads((HERE/(a+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(a+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),v["output_sha256"])
        self.assertEqual(v["scoped_results"]["published_total_only_without_identical_contributor_counts"],15)
        self.assertEqual(v["new_lexical_allocations"],0)
        self.assertTrue(all(not q["per_literal_original_form_match"] and not q["xml_lexical_frequency_transferred"] for q in map(json.loads,raw.splitlines())))
    def test_BNC_exact_document_evidence_is_a_floor_not_the_aggregate(self):
        c=json.loads((HERE/"bnc-exact-independent-document-control-links-receipt.json").read_text())
        d=json.loads((HERE/"bnc-all-word-identical-document-controls-receipt.json").read_text())
        r=json.loads((HERE/"bnc-all-lexical-word-identical-document-controls-receipt.json").read_text())
        self.assertEqual((c["checked_Oxford_XML_documents"],c["unique_candidate_document_fingerprints"]),(4049,3270))
        self.assertEqual((d["complete_multiset_matches"],r["complete_multiset_matches"]),(0,42))
        self.assertEqual(r["quarantined_literal_words"],["amp","apos","doc","quot"])
        x=gzip.decompress((HERE/"bnc-original-document-lexical-floors.jsonl.gz").read_bytes())
        q=json.loads((HERE/"bnc-original-document-lexical-floors-receipt.json").read_text())
        self.assertEqual(sha256(x).hexdigest(),q["output_sha256"])
        rows={a["word"]:a for a in map(json.loads,x.splitlines())}
        self.assertEqual(len(rows),6)
        self.assertEqual(rows["extension"]["bnc_independent_grammar_lower_typed_count"],4)
        self.assertTrue(all(0<a["F"][0]<a["F"][1] for a in rows.values()))
        self.assertTrue(all(not a["sense_frequency_assigned"] and not a["full_source_frequency_assigned"] for a in rows.values()))
    def test_cached_original_spelling_source_warm_matches_full_replay(self):
        import tempfile
        from frequency_source_spelling_cache import wanted_source_rows
        from replay_raw_ipm_sources import broad
        p=json.loads((HERE/"stage643-pinned-frequency-source-cache-parity-receipt.json").read_text())
        self.assertEqual(len({r["exact_output_uncompressed_sha256"] for r in p["runs"]}),1)
        self.assertEqual(p["runs"][-1]["cache_hits"],23)
        self.assertTrue(p["byte_identical_to_full_pinned_source_replay"])
        with tempfile.TemporaryDirectory() as path:
            w=Path(path);source=w/"source.json";cache=w/"cache"
            source.write_text(json.dumps({"0001":{"Résumé":2},"0030":{"resume":3.5}}))
            locked={"id":"fr/frozen-fixture.json","sha256":sha256(source.read_bytes()).hexdigest(),"records":2}
            q={broad("résumé"),broad("unknown")}
            x,hit=wanted_source_rows(cache,source,locked,q)
            self.assertFalse(hit)
            self.assertEqual(x[broad("résumé")],[("0001","Résumé",2),("0030","resume",3.5)])
            self.assertNotIn(broad("unknown"),x)
            with next(cache.glob("*.sqlite")).open("ab") as f:f.write(b"changed bytes")
            y,hit=wanted_source_rows(cache,source,locked,q)
            self.assertFalse(hit)
            self.assertEqual(x,y)

    def test_independent_prefix_role_narrows_only_that_outside_candidate_comparison(self):
        n="french-observed-independent-prefix-excludes-wrong-model"
        p=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        candidates={a["word"]:a for a in map(json.loads,b.splitlines())}
        self.assertEqual(len(candidates),25)
        self.assertEqual(candidates["inintentionnellement"]["independently_named_outside_prefix"],"in- (negative)")
        self.assertTrue(all(q["conserve_other_POS_or_homographs"] and q["no_membership_or_F_granted"] for q in candidates.values()))
        r=json.loads((HERE/"cross-source-model-frontier-ranking-receipt.json").read_text())
        self.assertEqual(r["exact_outside_prefix_roles_excluded_from_wrong_working_model"],25)

    def test_strict_intervals_do_not_pick_ties_or_release_the_empty_independent_packet(self):
        from compile_strict_rank_evidence_worklist import interval_state
        from verify_blank_independent_annotator_packet import run
        self.assertEqual(interval_state(3,3),"touching_bound_does_not_break_tie")
        self.assertEqual(interval_state(None,3),"unbounded_or_no_positive_incumbent")
        self.assertEqual(interval_state(2.999,3),"strictly_below_a_verified_leader_floor")
        p=json.loads((HERE/"stage643-interval-first-competitive-worklist-receipt.json").read_text())
        strict={"ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor"}
        pairs={(m["model"],i) for m in generated_rows("model-frequency-frontier-priorities")
               for reason,rows in m["frontier_candidates_by_reason"].items() if reason in strict
               for i,_ in rows}
        reviewed={q["scope"]:q for q in generated_rows("integrated-reviewed-bindings")}
        exact={i for i,q in reviewed.items() if q["frequency_F"] is not None}
        pending={i for g in generated_rows("stage643-exclusive-outstanding-evidence")
                 for i in g["scopes_awaiting_current_formative_proof"]+g["scopes_awaiting_typed_frequency_proof"]}
        low={(m,i) for m,i in pairs if i in pending and i not in exact}
        high={(m,i) for m,i in pairs if i not in exact}
        # CI is a clean checkout: the complete private scope ledger is not
        # published. Bound both counts using only tracked evidence there.
        self.assertGreater(len(low),0)
        claimed=p["archival_model_scope_pairs_without_point_frequency_already_strictly_lower"]
        self.assertLessEqual(len(low),claimed)
        self.assertLessEqual(claimed,len(high))
        distinct=p["distinct_archival_lexical_scopes_in_that_pair_count"]
        self.assertLessEqual(len({i for _,i in low}),distinct)
        self.assertLessEqual(distinct,len({i for _,i in high}))
        if (HERE/"integrated-model-scope-evidence.jsonl.gz").is_file():
            live={q["scope"]:q for q in generated_rows("integrated-model-scope-evidence")}
            policies={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
            checks={(m,i) for m,i in high if live[i]["authority"] in policies and live[i]["frequency_F"] is None}
            self.assertEqual(claimed,len(checks))
            self.assertEqual(distinct,len({i for _,i in checks}))
            self.assertTrue(all(live[i]["role"]!="base" and live[i]["owner"] is None for _,i in checks))
        self.assertTrue(p["no_global_model_pool_attestation"])
        q=json.loads((HERE/"stage643-blank-independent-annotator-packet-receipt.json").read_text())
        self.assertFalse(q["score_or_official_evaluation_permission_granted"])
        self.assertEqual(q["scored_items"],0)
        self.assertEqual(q["blank_form_bytes_sha256"],sha256((HERE/"independent-annotator-blank-form.json").read_bytes()).hexdigest())

    def test_one_more_literal_source_is_not_treated_as_decisive_or_as_corpus_evidence(self):
        n="stage643-french-securus-multi-source-counterfactual"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        p=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        self.assertEqual(p["candidate_can_win_by_one_new_full_literal_source_alone"],[])
        self.assertTrue(p["conditional_only"] and p["no_missing_value_imputed"])
        q=json.loads((HERE/"stage643-fr-opus2018-partial-context-inspection-receipt.json").read_text())
        self.assertEqual((q["range_count_verified"],q["all_ranges"],q["crc_checked_title_members"]),(18,188,7131))
        self.assertFalse(q["full_original_release_control_parity_verified"])
        self.assertTrue(q["no_lexical_frequency_granted_until_source_parity"] and q["source_text_not_shared"])

    def test_french_external_positive_lower_bound_is_not_a_competitor_win(self):
        n="stage643-french-securus-outside-exact-book-wiki-positive-guards"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        z=list(map(json.loads,b.splitlines()))
        self.assertEqual({a["scope_word"] for a in z},{"sûr","assurer"})
        self.assertTrue(all(a["crosses_incumbent_proven_lower"] and not a["provably_beats_incumbent_entire_interval"] for a in z))
        self.assertTrue(all(a["membership_not_added"] and a["global_pool_not_approved"] for a in z))
        rs=next(curr for line in gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes()).splitlines()
                if (curr:=json.loads(line))["model"]=="stage643:model:cur:fr:prefix:apart:se")
        self.assertEqual(rs["working_ranking_status"],"archive_unique_external_competitor_open")
        self.assertIsNone(rs["final_representative"])
        self.assertEqual({x["key"] for x in rs["observed_outside_candidates"] if x.get("documented_positive_outside_lexical_F_evidence")},{"sûr","assurer"})

    def test_exact_primary_bilingual_gloss_accepts_only_the_already_confirmed_scope(self):
        n="independent-german-russian-primary-gloss-branches"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        rows={q["word"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual({r["exact_archive_POS"] for r in rows.values()},{"noun","adj"})
        self.assertTrue(r["conducted_solely_on_prior_confirmed_archive_scopes"])
        self.assertEqual(rows["mental"]["first_component"],"-alis")
        self.assertEqual(rows["спектр"]["first_component"],"-trum")
        self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in rows.values()))
        current={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        self.assertTrue(all(current[q["archive_id"]]["documented_model"]==q["stable_model"] and current[q["archive_id"]]["frequency_F"][0]>0 for q in rows.values()))

    def test_congressus_assembly_nouns_only_receive_documented_models_not_frequency(self):
        f="congressus-shared-classical-assembly-noun-branches"
        b=gzip.decompress((HERE/(f+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(f+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertEqual({q["word"] for q in data},{"congress","Kongress","congrès","congresso","congreso"})
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data}),5)
        control={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in data:
            self.assertEqual(q["exact_archive_POS"],"noun")
            self.assertEqual(q["first_component"],"con-:together")
            now=control[q["archive_id"]]
            self.assertEqual(now["documented_model"],q["stable_model"])
            self.assertIsNone(now["frequency_F"])
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])

    def test_aspectus_recipient_nominal_proof_does_not_allocate_frequency(self):
        co="aspectus-numbered-noun-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertEqual({q["word"] for q in data},{"aspect","Aspekt","aspecto","aspetto","аспект"})
        self.assertEqual({q["language"] for q in data},{"de","en","es","fr","it","ru"})
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data}),6)
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in data:
            self.assertEqual((q["exact_archive_POS"],q["numbered_latin_head"]),("noun","aspectus2 (noun n3959)"))
            self.assertEqual(q["stable_model"],f'stage643:model:spec:{q["language"]}:prefix:direction:ad')
            curr=bound[q["archive_id"]]
            self.assertEqual(curr["documented_model"],q["stable_model"])
            self.assertIsNone(curr["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        ru=next(q for q in data if q["language"]=="ru")
        self.assertIn("through French",ru["decision_reason"])
        t=json.loads((HERE/"stage643-aspectus-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(6,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_manufactura_scopes_document_the_compound_not_one_intermediary_or_frequency(self):
        co="manufactura-medieval-compound-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","es","fr","it","ru"})
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),5)
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual((q["exact_documented_POS"],q["first_component"]),("noun","manu-:lexical_compound"))
            self.assertEqual(q["stable_model"],f"stage643:model:fac:{l}:latin-pivot:manufactura")
            curr=bound[q["archive_id"]]
            self.assertEqual(curr["documented_model"],q["stable_model"])
            self.assertIsNone(curr["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        self.assertEqual(data["es"]["original_archive_POS"],"unknown")
        self.assertIn("No single intermediary is asserted",data["ru"]["decision_reason"])
        t=json.loads((HERE/"stage643-manufactura-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(5,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_factura_proof_keeps_the_french_invoice_outside_the_creation_scope(self):
        co="factura-distinct-early-nominal-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","es","fr","it"})
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),4)
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual((q["exact_archive_POS"],q["first_component"]),("noun","-tura"))
            self.assertEqual(q["stable_model"],f"stage643:model:fac:{l}:latin-pivot:factura")
            curr=bound[q["archive_id"]]
            self.assertEqual(curr["documented_model"],q["stable_model"])
            self.assertIsNone(curr["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
            self.assertEqual(q["french_invoice_excluded_from_this_exact_evidence"],l=="fr")
        self.assertIn("A9F0065",str(data["fr"]["reference"]))
        self.assertEqual(data["fr"]["archive_id"],"et11:membership:1251")
        t=json.loads((HERE/"stage643-factura-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(4,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_bill_noun_routes_do_not_compete_with_artistic_facture_but_historical_facturer_stays(self):
        co="french-facture-outside-exact-commercial-homographs"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["word"]:q for q in map(json.loads,b.splitlines())}
        excluded={"facturation","facturette","facturier","surfacturation"}
        self.assertEqual({q["word"] for q in data.values() if q["exclude_only_observed_exact_native_POS_from_this_model"]},excluded)
        self.assertTrue(all(q["no_membership_or_frequency_granted"] for q in data.values()))
        self.assertTrue(data["facturer"]["retained_historical_creation_homograph"])
        r=json.loads((HERE/"cross-source-model-frontier-ranking-receipt.json").read_text())
        self.assertEqual(r["exact_outside_homographic_parent_routes_excluded"],4)
        self.assertEqual(r["globally_picked_representatives"],0)
        lines=gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes()).splitlines()
        a=next(q for q in map(json.loads,lines) if q["model"]=="stage643:model:fac:fr:latin-pivot:factura")
        ranked={q["key"]:q for q in a["observed_outside_candidates"]}
        self.assertTrue(all(ranked[w]["every_observed_reading_is_excluded_from_this_model_only"] and not ranked[w]["can_overtake_current_floor"] for w in excluded))
        self.assertTrue(ranked["facturer"]["can_overtake_current_floor"])
        self.assertFalse(a["global_candidate_inventory_closed"])

    def test_factor_agent_branch_keeps_three_archived_exact_nouns(self):
        co="factor-classical-agent-noun-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","es","fr"})
        self.assertIn("own production",rec["not_adjudicated_it_fattore_exact_self_operating_farmer"])
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),3)
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual((q["exact_archive_POS"],q["first_component"]),("noun","-tor"))
            self.assertEqual(q["stable_model"],f"stage643:model:fac:{l}:latin-pivot:factor")
            self.assertEqual(q["numbered_latin_head"],"factor n17531")
            curr=bound[q["archive_id"]]
            self.assertEqual(curr["documented_model"],q["stable_model"])
            self.assertIsNone(curr["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        t=json.loads((HERE/"stage643-factor-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(3,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_factum_nouns_are_separate_from_fatto_archived_adjective(self):
        co="factum-distinct-substantivized-recipient-nouns"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["word"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"fact","hecho"})
        self.assertEqual(rec["not_adjudicated_it_fatto_archive_adjective"]["archived_scope"],"et11:membership:1349")
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in data.values():
            self.assertEqual((q["exact_archive_POS"],q["first_component"]),("noun","factum_nominalization"))
            self.assertEqual(q["numbered_latin_head"],"factum n17533")
            now=bound[q["archive_id"]]
            self.assertEqual(now["documented_model"],q["stable_model"])
            self.assertIsNone(now["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        self.assertNotIn("et11:membership:1349",bound)
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),2)
        t=json.loads((HERE/"stage643-factum-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(2,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_mortifico_death_branch_ignores_the_appended_opposite_comparison(self):
        co="mortifico-death-compound-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"en","fr","it"})
        self.assertIn("anatomical_loss_of_vitality",next(k for k in rec if k.startswith("not_adjudicated")))
        self.assertIn("comparison is not a donor",data["it"]["decision_reason"])
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["exact_archive_POS"],"verb" if l=="it" else "noun")
            self.assertEqual(q["first_component"],"morti-:lexical_compound")
            self.assertEqual(q["stable_model"],f"stage643:model:fac:{l}:latin-pivot:mortifico")
            now=bound[q["archive_id"]]
            self.assertEqual(now["documented_model"],q["stable_model"])
            self.assertIsNone(now["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        self.assertNotIn("es",data)
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),3)
        t=json.loads((HERE/"stage643-mortifico-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(3,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_spanish_transitive_medical_mortificar_uses_separate_printed_evidence(self):
        co="mortificar-spanish-anatomical-early-compound"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        q,=map(json.loads,b.splitlines())
        self.assertEqual((q["archive_id"],q["exact_archive_POS"],q["stable_model"]),
                         ("et11:membership:1341","verb","stage643:model:fac:es:latin-pivot:mortifico"))
        self.assertIn("transitive medical reading",q["reference"][0][1])
        self.assertTrue(q["membership_unchanged"])
        self.assertFalse(q["frequency_transferred"])
        bound={x["scope"]:x for x in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        now=bound[q["archive_id"]]
        self.assertEqual(now["documented_model"],q["stable_model"])
        self.assertIsNone(now["frequency_F"])
        t=json.loads((HERE/"stage643-mortificar-es-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(1,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_dent_classical_compounds_keep_archived_recipient_readings_distinct(self):
        co="dent-two-classical-compound-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["archive_id"].split(":")[-1]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"3543","3559","3562","3568","3576","3579"})
        self.assertEqual({q["first_component"] for q in data.values()},{"tri-:numeral_compound","fricare:lexical_compound"})
        self.assertEqual(data["3568"]["exact_archive_POS"],"adj")
        self.assertEqual(data["3579"]["exact_archive_POS"],"adj")
        self.assertEqual(data["3562"]["exact_archive_POS"],"noun")
        self.assertIn("noun-like gloss",rec["held_es_dentifrico"])
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in data.values():
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            if q["archive_id"].split(":")[-1] not in {"3562","3568"}:
                self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-dent-compounds-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(6,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_dentitio_earlier_verb_is_distinct_from_dentiste_occupation(self):
        co="dentitio-and-dentiste-exact-recipient-readings"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["archive_id"].split(":")[-1]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"3541","3550","3551","3557","3567","3575"})
        self.assertEqual(data["3550"]["stable_model"],"stage643:model:dent:de:french-pivot:dentiste")
        self.assertIn("tooth-set",data["3541"]["decision_reason"])
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for i,q in data.items():
            if i!="3550":
                self.assertEqual(q["stable_model"],f'stage643:model:dent:{q["language"]}:latin-pivot:dentio')
                self.assertIn("first numbered verb",q["decision_reason"])
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-dentition-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(6,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_sonata_requires_the_exact_music_noun_in_all_six_recipient_languages(self):
        co="sonata-substantivized-music-recipient-nouns"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","en","es","fr","it","ru"})
        self.assertEqual(data["es"]["reference"][0][2],972658)
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["stable_model"],f"stage643:model:son:{l}:latin-pivot:sonare")
            self.assertEqual(q["exact_archive_POS"],"noun")
            self.assertIn("contrasted cantata",q["decision_reason"])
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            if l!="es":
                self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-sonata-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(6,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_intervallum_exact_spacing_nouns_do_not_inherit_the_adjacent_head(self):
        co="intervallum-classical-spacing-recipient-nouns"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","es","fr","it","ru"})
        self.assertEqual(data["es"]["reference"][0][2],80504)
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["stable_model"],f"stage643:model:inter:{l}:latin-pivot:intervallum")
            self.assertEqual(q["exact_archive_POS"],"noun")
            self.assertIn("veho do not belong",q["decision_reason"])
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-intervallum-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(5,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_vocabulum_same_first_model_keeps_two_german_lexemes_distinct(self):
        co="vocabulum-naming-and-vocabulary-recipient-nouns"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["archive_id"].split(":")[-1]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"12678","12692","12693","12708","12725","12743"})
        de,base=data["12692"],data["12693"]
        self.assertNotEqual(de["lexeme"],base["lexeme"])
        self.assertNotEqual(de["documented_immediate_route"],base["documented_immediate_route"])
        self.assertEqual(de["stable_model"],base["stable_model"])
        self.assertEqual(de["previous_single_formative_blocker_group"],base["previous_single_formative_blocker_group"])
        self.assertIn("not established",rec["held_ru_vokabulyar"])
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in data.values():
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-vocabulum-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(5,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_vivarium_place_nouns_are_more_than_grammatical_neuters(self):
        co="vivarium-lexicalized-place-recipient-nouns"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"de","en","fr","it","ru"})
        self.assertEqual(data["it"]["word"],"vivaio")
        self.assertIn("nursery use",data["it"]["decision_reason"])
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["stable_model"],f"stage643:model:viv:{l}:latin-pivot:vivarius")
            self.assertEqual(q["exact_archive_POS"],"noun")
            self.assertIn("not a new lexical scope",q["decision_reason"])
            self.assertTrue(q["membership_unchanged"])
            self.assertFalse(q["frequency_transferred"])
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            if l!="fr":
                self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-vivarium-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(5,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_classical_batch_queue_reports_potential_not_proof(self):
        co="stage643-classical-donor-review-batches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        x=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(x),rec["available_candidate_clusters"])
        self.assertEqual(len({r["scope"] for q in x for r in q["scopes"]}),rec["distinct_candidate_scopes"])
        self.assertGreater(rec["clusters_covering_multiple_pending_group_blockers"],0)
        self.assertTrue(all(q["direct_publisher_reading_still_required"] and not any(q[k] for k in (
            "approved_membership_changes","established_formations","established_frequencies")) for q in x))
        blocker="stage643-exclusive-outstanding-evidence"
        rec2=json.loads((HERE/(blocker+"-receipt.json")).read_text())
        self.assertEqual(rec["source_blocker_file"],rec2["output_sha256"])
        pool={g["old_model"]:set(g["scopes_awaiting_current_formative_proof"])
              for g in map(json.loads,gzip.decompress((HERE/(blocker+".jsonl.gz")).read_bytes()).splitlines())}
        for q in x:
            for k in q["groups_with_all_missing_slots_in_this_batch"]:
                self.assertEqual({r["scope"] for r in q["scopes"] if r["old_model"]==k},pool[k])

    def test_warm_indexed_route_replay_is_a_paired_performance_receipt(self):
        r=json.loads((HERE/"stage643-indexed-documentary-route-replay-parity.json").read_text())
        self.assertEqual(r["full_saved_proposal_rows"],5466255)
        self.assertEqual(r["previous_full_saved_proposal_passes_per_replay"],2)
        self.assertEqual(r["regenerated_outputs_byte_identical"],len(r["regenerated_outputs_sha256"]))
        self.assertGreaterEqual(r["regenerated_outputs_byte_identical"],29)
        self.assertEqual((r["frequency_values_changed"],r["archival_scope_ids_changed"]),(0,0))
        self.assertFalse(r["production_changed"] or r["global_ranking_attested"])

    def test_native_source_lookup_distinguishes_paraphrase_and_missing_heads_without_assigning(self):
        co="stage643-classical-batch-source-locators"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        x={q["scope"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(len(x),rec["batch_scope_count"])
        from collections import Counter
        lookup=Counter("reading:"+q["lookup_diagnostic"] for q in x.values())
        self.assertEqual(dict(lookup),{k:v for k,v in rec["reading_and_graph_diagnostics"].items() if k.startswith("reading:")})
        self.assertGreater(lookup["reading:head_and_POS_available_meaning_mapping_requires_review"],
                           lookup["reading:no_exact_native_head_in_pinned_edition"])
        self.assertTrue(all(not any(q[k] for k in ("membership_attested_here","model_attested_here","frequency_attested_here")) for q in x.values()))
        self.assertTrue(any(q["latin_named_heads"] and q["pinned_native_articles"] for q in x.values()))

    def test_combined_formation_receipt_preruns_three_distinct_cohorts_without_changing_frequency(self):
        r=json.loads((HERE/"stage643-combined-formation-multi-cohort-parity.json").read_text())
        self.assertEqual(len(r["unique_source_cohorts"]),3)
        self.assertEqual((r["new_exact_formations"],r["from_first_formation_blocker_to_frequency_only"]),(15,14))
        self.assertEqual(r["before"]["scopes_with_exact_lexical_frequency"],r["after"]["scopes_with_exact_lexical_frequency"])
        self.assertFalse(r["production_changed"] or r["newly_finalized_representatives"])

    def test_modestus_keeps_the_humble_adjective_separate_from_modulus(self):
        co="modestus-exact-measure-adjective-recipients"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"en","es","fr","it"})
        integrated={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["stable_model"],f"stage643:model:mod:{l}:latin-pivot:modestus")
            self.assertEqual(q["exact_archive_POS"],"adj")
            self.assertEqual(integrated[q["archive_id"]]["documented_model"],q["stable_model"])
            self.assertIsNone(integrated[q["archive_id"]]["frequency_F"])
        t=json.loads((HERE/"stage643-modestus-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(4,0))

    def test_two_compounds_replay_together_without_frequency_or_membership_changes(self):
        names=("unanimus-one-mind-compound-recipients","monoculus-optical-recipient-nouns")
        expected={"unanimus-one-mind-compound-recipients":8,"monoculus-optical-recipient-nouns":4}
        result=json.loads((HERE/"stage643-two-lexical-compounds-parity.json").read_text())
        self.assertEqual((result["new_exact_formations"],result["from_first_formation_blocker_to_frequency_only"]),(12,8))
        self.assertEqual(result["before"]["scopes_with_exact_lexical_frequency"],result["after"]["scopes_with_exact_lexical_frequency"])
        for co in names:
            b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
            rec=json.loads((HERE/(co+"-receipt.json")).read_text())
            self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
            self.assertEqual(result["unique_source_cohorts"][co],rec["output_sha256"])
            x=list(map(json.loads,b.splitlines()))
            self.assertEqual(len(x),expected[co])
            self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in x))

    def test_validation_admissibility_partition_counts_do_not_relax_acceptance(self):
        r=json.loads((HERE/"stage643-partition-admissibility-audit.json").read_text())
        # The withheld population is frozen; only the approved development worklist may shrink.
        self.assertEqual(r["groups_by_partition_policy"]["held_internal_validation_not_development_work"],850)
        self.assertEqual(r["scopes_by_partition_policy"]["held_internal_validation_not_development_work"],1615)
        pending={q["archived_scope"]:q["archive_group"] for q in generated_rows("stage643-development-registry-extension-rebind-queue")}
        self.assertEqual(r["groups_by_partition_policy"]["development_evidence_to_reopen"],len(set(pending.values())))
        self.assertEqual(r["scopes_by_partition_policy"]["development_evidence_to_reopen"],len(pending))
        self.assertEqual(sum(r["groups_by_partition_policy"].values()),r["archived_admissibility_blocker_groups"])
        self.assertTrue(r["aggregate_partition_counts_only"] and r["no_labels_or_comparisons_exported"])
        self.assertTrue(r["independent_acceptance_unchanged"])
        self.assertFalse(r["production_changed"] or r["no_closed_groups"])

    def test_pan_archival_bridge_transfers_only_the_two_preexisting_exact_scope_links(self):
        co="pan-reopened-exact-archival-development-bridges"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        x={q["archive_id"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(x),{"et11:membership:13054","et11:membership:13069"})
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for i,q in x.items():
            self.assertEqual(q["partition"],"development")
            self.assertTrue(q["old_archive_working_membership_recovered"] and q["membership_unchanged"])
            self.assertEqual(bound[i]["authority"],"exact_confirmed_archive_scope")
            self.assertEqual(bound[i]["documented_model"],q["stable_model"])
            self.assertIsNone(bound[i]["frequency_F"])
            self.assertIsNone(bound[i]["final_representative"])
        t=json.loads((HERE/"stage643-pan-admissibility-bridge-parity.json").read_text())
        self.assertTrue(t["validation_partition_unchanged"])
        self.assertEqual((t["archive_development_groups_relinked"],t["normative_memberships_created"]),(2,0))

    def test_vivifico_life_branch_remains_distinct_from_mortifico(self):
        co="vivifico-life-compound-recipient-branches"
        b=gzip.decompress((HERE/(co+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(co+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={q["language"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"en","es","it"})
        self.assertTrue(rec["excludes_mortifico_as_donor"])
        bound={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for l,q in data.items():
            self.assertEqual(q["exact_archive_POS"],"noun" if l=="en" else "verb")
            self.assertEqual(q["first_component"],"vivi-:lexical_compound")
            self.assertEqual(q["stable_model"],f"stage643:model:fac:{l}:latin-pivot:vivifico")
            now=bound[q["archive_id"]]
            self.assertEqual(now["documented_model"],q["stable_model"])
            self.assertIsNone(now["frequency_F"])
            self.assertTrue(q["membership_unchanged"] and not q["frequency_transferred"])
        self.assertEqual(len({q["previous_single_formative_blocker_group"] for q in data.values()}),3)
        t=json.loads((HERE/"stage643-vivifico-whole-group-transition.json").read_text())
        self.assertEqual((t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(3,0))
        self.assertEqual(t["before"]["scopes_with_exact_lexical_frequency"],t["after"]["scopes_with_exact_lexical_frequency"])

    def test_frequentative_dictare_excludes_the_noun_and_mixed_original_tags(self):
        def read(n):
            data=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
            r=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(sha256(data).hexdigest(),r["output_sha256"])
            return r,list(map(json.loads,data.splitlines()))
        _,m=read("classical-dictare-exact-recipient-verbs")
        self.assertEqual({r["word"] for r in m},{"dictate","dicter","dictar","dettare"})
        self.assertTrue(all(r["exact_archive_POS"]=="verb" and r["stable_model"].endswith(":latin-pivot:dicto") for r in m))
        r,out=read("bnc-document-dictare-context-guarded-verbal-frequency")
        self.assertEqual((r["prior_candidate_tokens"],r["necessary_conflict_count"],r["retained_exclusive_verb_tokens"]),(895,27,868))
        self.assertEqual(out[0]["word"],"dictate")
        self.assertTrue(r["never_allocates_individual_sense_frequency"])
        current={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        self.assertTrue(all(current[x["archive_id"]]["documented_model"]==x["stable_model"] and current[x["archive_id"]]["frequency_F"] is not None for x in m))

    def test_shared_ngml_compound_has_recipient_specific_frequency_and_agenda_stays_lexical(self):
        def take(n):
            b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
            p=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
            return p,list(map(json.loads,b.splitlines()))
        _,a=take("mlw-agenda-exact-lexical-noun-branches")
        r,z=take("ngml-exact-manutenere-recipient-branches")
        self.assertEqual({q["language"] for q in a},{"en","it","es"})
        self.assertEqual({q["first_component"] for q in a},{"-nd-:lexicalized_gerundive"})
        self.assertEqual({q["first_component"] for q in z},{"manu-:lexical_compound"})
        self.assertTrue(all(q["membership_unchanged"] and not q["frequency_transferred"] for q in a+z))
        h,rows=take("bnc-document-ngml-manutenere-context-guarded-verbal-frequency")
        self.assertEqual((h["necessary_conflict_count"],h["retained_exclusive_verb_tokens"]),(46,8514))
        self.assertTrue(h["never_allocates_individual_sense_frequency"] and rows[0]["exact_source_verbal_context_tags"])
        allr={q["scope"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in a+z:
            o=allr[q["archive_id"]]
            self.assertEqual((o["documented_model"],o["documented_first_component"]),(q["stable_model"],q["first_component"]))
            self.assertEqual(o["frequency_F"] is None,q["word"]=="agenda" and q["language"]=="en")

    def test_mlw_exact_borrowings_do_not_conflate_native_italian_suffix_or_homographs(self):
        def rows(n):
            b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
            p=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
            return list(map(json.loads,b.splitlines()))
        cases={r["word"]:r for r in rows("mlw-exact-medieval-recipient-branches")}
        self.assertEqual(len(cases),8)
        self.assertEqual(cases["dental"]["stable_model"].split(":",4)[-1],"latin-pivot:dentalis")
        self.assertEqual(cases["dentale"]["stable_model"].split(":",4)[-1],"native-suffix:relational:-ale")
        self.assertEqual(cases["consecutive"]["stable_model"].split(":",4)[-1],cases["consécutif"]["stable_model"].split(":",4)[-1])
        self.assertTrue(all(r["original_article_text_not_redistributed"] and r["membership_unchanged"] and not r["frequency_transferred"] for r in cases.values()))
        en=rows("stage643-mlw-english-unambiguous-source-tags")
        self.assertEqual(sum(r["independent_unambiguous_adjective_tags"] for r in en),1541)
        self.assertTrue(all(r["no_sense_counts_assigned"] for r in en))
        t={r["scope"]:r for r in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        self.assertIsNone(t[cases["dentale"]["archive_id"]]["frequency_F"])
        self.assertEqual(sum(t[r["archive_id"]]["frequency_F"] is not None for r in cases.values()),7)

    def test_mlw_bookmarks_are_only_exact_source_locators(self):
        from audit_mlw_bookmarked_exact_donors import safe_bookmark_components
        self.assertEqual(safe_bookmark_components("1. *ad-testo (Vw.)"),[])
        self.assertEqual(safe_bookmark_components("2. *convolutio, convolutus"),["conuolutio","conuolutus"])
        self.assertEqual(safe_bookmark_components("I-1"),[])
        p=json.loads((HERE/"stage643-mlw-exact-donor-page-locators-receipt.json").read_text())
        self.assertEqual((len(p["publisher_PDFs"]),p["held_archival_scopes_with_source_page"]),(14,65))
        self.assertEqual(p["recipient_scopes_not_found_in_three_other_lookups"],37)
        self.assertTrue(p["bookmarks_not_acceptance"] and p["source_bytes_not_redistributed"])

    def test_anglo_norman_words_are_bound_without_attributing_airport_token_to_falconry(self):
        def take(n):
            d=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
            p=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(sha256(d).hexdigest(),p["output_sha256"])
            return list(map(json.loads,d.splitlines()))
        falcon,=take("anglo-norman-falconry-exact-branches")
        garment,=take("anglo-norman-vesture-exact-neutral-branches")
        self.assertEqual((falcon["word"],falcon["exact_archive_POS"],falcon["first_component"]),("reclaim","noun","re-"))
        self.assertEqual((garment["word"],garment["exact_archive_POS"],garment["first_component"]),("vesture","noun","-ure"))
        a,=take("stage643-anglo-norman-reclaim-conflicting-original-noun-witness")
        self.assertIsNone(a["historical_falconry_lexical_F_after_context_gate"])
        self.assertTrue(a["lower_frequency_witness_refuted_for_exact_scope"] and a["missing_amount_not_zero"])
        self.assertTrue(a["shared_corpus_context_text_not_published"])
        bindings={r["scope"]:r for r in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in (falcon,garment):
            n=bindings[q["archive_id"]]
            self.assertEqual(n["documented_model"],q["stable_model"])
            self.assertIsNone(n["frequency_F"])
        g=json.loads((HERE/"stage643-med-modern-index-exact-documentary-locators-receipt.json").read_text())
        self.assertEqual((g["scopes_with_unique_mapped_source_ID"],g["groups_with_unique_locators_for_all_pending_scopes"]),(440,181))
        self.assertTrue(g["no_normative_approvals"] and g["source_text_not_redistributed"])

    def test_georges_original_route_does_not_promote_unproved_thirds_or_redistribute_entries(self):
        def dataset(slug):
            receipt=json.loads((HERE/(slug+"-receipt.json")).read_text())
            raw=gzip.decompress((HERE/(slug+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),receipt["output_sha256"])
            return receipt,list(map(json.loads,raw.splitlines()))
        n="georges1913-exact-recipient-branches"
        r,routes=dataset(n)
        self.assertEqual((r["exact_historical_cohorts"],len(routes)),(4,8))
        self.assertTrue(all(q["no_source_article_text_redistributed"] and q["membership_unchanged"] and not q["frequency_transferred"] for q in routes))
        self.assertFalse(any(q["word"] in ("reclaim","sacrifice","vesture") for q in routes))
        self.assertEqual({q["stable_model"].split(":",4)[-1] for q in routes if q["word"] in ("attractive","atractivo")},{"prefix:direction:ad"})
        g=json.loads((HERE/"stage643-georges1913-exact-head-locators-receipt.json").read_text())
        self.assertEqual((g["original_source_lookup_records"],g["matched_scopes_not_in_prior_Du_Cange_or_Gaffiot_lookups"]),(54743,24))
        self.assertTrue(g["no_source_content_redistributed"] and g["no_lexical_or_frequency_claims_accepted_by_lookup"])
        p=json.loads((HERE/"stage643-georges-whole-first-blocker-worklist-receipt.json").read_text())
        self.assertEqual((p["possible_whole_first_gate_opportunities"],p["groups_actually_advanced_by_this_plan"]),(8,0))
        proof={}
        for a in ("french-"+n+"-original-frequencies","italian-"+n+"-original-frequencies","spanish-german-"+n+"-original-frequencies",
                  "bnc-document-"+n+"-lexical-floors-plus-disjoint-witnesses"):
            _,v=dataset(a)
            proof.update((q["scope"],q) for q in v)
        self.assertEqual(set(proof),{r["archive_id"] for r in routes})
        for q in routes:
            f=proof[q["archive_id"]]
            self.assertEqual((f["lexeme"],f["sense"],f["first_component"]),(q["lexeme"],q["sense"],q["first_component"]))
            self.assertGreater(f["F"][0],0)

    def test_independent_gaffiot_cohorts_preserve_source_roles_and_frequency_scopes(self):
        n="gaffiot1934-exact-recipient-branches"
        def dataset(slug):
            receipt=json.loads((HERE/(slug+"-receipt.json")).read_text())
            raw=gzip.decompress((HERE/(slug+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),receipt["output_sha256"])
            return {q.get("archive_id") or q["scope"]:q for q in map(json.loads,raw.splitlines())}
        rows=dataset(n)
        self.assertEqual(len(rows),7)
        d={q["stable_model"].split(":",4)[-1] for q in rows.values() if q["family"]=="et11:family:dorm"}
        self.assertEqual(d,{"latin-pivot:dormitorius"})
        self.assertTrue(all(q["membership_unchanged"] and not q["frequency_transferred"] for q in rows.values()))
        freq={}
        for a in ("italian-"+n+"-original-frequencies","spanish-german-"+n+"-original-frequencies",
                  "bnc-document-"+n+"-lexical-floors-plus-disjoint-witnesses"):
            freq.update(dataset(a))
        self.assertEqual(set(freq),set(rows))
        for i,q in freq.items():
            for k in ("lexeme","sense","first_component"):
                self.assertEqual(q[k],rows[i][k])
            self.assertGreater(q["F"][0],0)
        b=json.loads((HERE/"stage643-complete-candidate-search-warm-cache-parity-receipt.json").read_text())
        self.assertTrue(b["all_three_output_files_byte_identical"])
        self.assertEqual(len(b["output_sha256"]),3)
        self.assertFalse(b["includes_entire_stage_643_or_stage_64"])
        self.assertFalse(b["includes_manual_investigation"])

    def test_medieval_cohorts_reuse_historical_role_not_a_corpus_frequency(self):
        n="medieval-independent-grouped-branch-recoveries"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        d=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(d).hexdigest(),r["output_sha256"])
        self.assertEqual((r["verified_recipient_scope_count"],r["reviewed_independent_medieval_source_cohorts"]),(17,13))
        rows={a["word"]:a for a in map(json.loads,d.splitlines())}
        self.assertEqual(rows["retracción"]["stable_model"].split(":",4)[-1],rows["ritrazione"]["stable_model"].split(":",4)[-1])
        self.assertTrue(all(not q["frequency_transferred"] and q["membership_unchanged"] for q in rows.values()))
        d=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(d["original_lexical_F_for_batched_medieval_source_histories"],13)
        self.assertEqual(d["retrospectively_measured_fixed_snapshot_advanced_formation_blockers"],39)
        r=json.loads((HERE/"stage643-committed-first-blocker-throughput-checkpoint75-to-77.json").read_text())
        self.assertTrue(r["no_global_closure_inferred_from_moved_groups"])
        p=json.loads((HERE/"stage643-ranked-batches-by-blocker-movement-receipt.json").read_text())
        self.assertTrue(p["never_independent_validation_or_final_group_closure"])

    def test_independent_classical_nodes_are_not_modern_spelling_inferences(self):
        m="verified-independent-segmented-ancient-formations"
        q=json.loads((HERE/(m+"-receipt.json")).read_text())
        x=gzip.decompress((HERE/(m+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(x).hexdigest(),q["output_sha256"])
        rows={r["word"]:r for r in map(json.loads,x.splitlines())}
        self.assertEqual(q["exact_new_word_histories"],28)
        self.assertEqual(q["distinct_named_ancient_nodes"],24)
        self.assertEqual(rows["occur"]["first_component"],"ob-")
        self.assertEqual(rows["collaborer"]["first_component"],"con-")
        self.assertNotIn("avenue",rows)
        self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in rows.values()))
        p=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(p["original_lexical_F_for_independent_classically_segmented_prefix_histories"],22)

    def test_mediolatinate_source_lookup_is_not_normative_or_original_frequency_evidence(self):
        n=json.loads((HERE/"stage643-ducange-exact-alternative-medieval-coverage-receipt.json").read_text())
        self.assertEqual((n["edition_repository_revision"],len(n["medieval_source_files"])),(14,24))
        self.assertEqual((n["distinct_named_historical_forms_checked"],n["distinct_named_forms_with_head_lookup"]),(167,24))
        self.assertTrue(n["lookup_is_not_historical_parent_proof"] and n["no_medieval_raw_or_derived_article_text_published"])
        r=json.loads((HERE/"stage643-exact-bilingual-archive-gloss-witnesses-receipt.json").read_text())
        self.assertEqual(r["distinct_scopes_with_at_least_one_witness"],0)
        self.assertTrue(r["translation_witness_is_not_model_approval"])

    def test_exact_printed_classical_head_recovers_documented_branches_only(self):
        name="verified-exact-printed-latin-head-recoveries"
        q=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        rows=list(map(json.loads,b.splitlines()))
        self.assertEqual(q["by_language"],{"en":21,"es":5,"fr":17,"it":2})
        self.assertEqual(len(rows),45)
        words={v["word"] for v in rows}
        self.assertTrue({"invoke","exclaim","revolve","interrompre"}<=words)
        self.assertFalse({"intact","supposer","obstruction","report","procurar"} & words)
        self.assertTrue(all(v["independently_reviewed_stable_family_anchor_scopes"] and v["membership_unchanged"] and not v["frequency_transferred"] for v in rows))
        h=json.loads((HERE/"stage643-classical-publisher-presentation-recovery-receipt.json").read_text())
        self.assertEqual(h["investigated_actual_presented_source_rows"],99)
        self.assertTrue(h["no_automated_lexical_or_suffix_model_admission"])

    def test_Pfeifer_and_Treccani_canonical_slug_evidence_is_reading_bound(self):
        p=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(p["original_lexical_F_intervals_after_printed_head_lookup_fix"],34)
        self.assertEqual((p["current_Pfeifer_exact_earlier_role_recoveries"],p["original_German_lexical_F_for_Pfeifer_exact_earlier_roles"]),(9,9))
        self.assertEqual((p["numbered_or_ASCII_publisher_slug_exact_historical_recoveries"],p["original_Italian_lexical_F_after_numbered_or_ASCII_publisher_slug_recovery"]),(4,3))
        self.assertEqual(p["independent_numeric_mismatches"],0)
        d=json.loads((HERE/"non-regression-from-6b78573-receipt.json").read_text())
        self.assertTrue(d["unsafe_regressions"]==0 and d["independently_classified_accounting"]["prior_F_preserved_or_tightened"]==895)

    def test_Treccani_new_routes_have_source_roles_and_keep_prior_intervals(self):
        name="treccani-exact-earlier-donor-role-recoveries"
        q=json.loads((HERE/(name+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),q["output_sha256"])
        r={t["word"]:t for t in map(json.loads,raw.splitlines())}
        self.assertEqual(len(r),18)
        self.assertEqual(r["astinenza"]["stable_model"],"stage643:model:ten:it:prefix:distance:abs")
        self.assertNotIn("intersezione",r)
        self.assertTrue(all(not t["frequency_transferred"] and t["membership_unchanged"] for t in r.values()))
        f=json.loads((HERE/("italian-"+name+"-original-frequencies-receipt.json")).read_text())
        self.assertEqual(f["exact_positive_lexical_lanes"],14)
        self.assertEqual(len(f["preserved_nonallocated_word_scopes"]),4)
        n=json.loads((HERE/"non-regression-from-85a6846-receipt.json").read_text())
        self.assertEqual(n["independently_classified_accounting"]["prior_F_preserved_or_tightened"],881)
        self.assertEqual(n["unsafe_regressions"],0)

    def test_owner_keeps_tendon_archive_and_denies_only_derivative_ranking(self):
        from prioritize_model_ranking_blockers import classify
        n="owner-exact-model-decisions-20261203"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        scope=json.loads(gzip.decompress((HERE/(n+"-derivative-rank-exclusions.jsonl.gz")).read_bytes()))
        self.assertEqual(q["derivative_rank_only_exclusions"],1)
        self.assertEqual((scope["word"],scope["sense"]),("tendon","et11:sense:11876"))
        self.assertTrue(scope["archive_and_sources_preserved"] and scope["etymology_remains_disputed"])
        self.assertFalse(scope["other_readings_excluded"])
        row=self.row(scope["archive_id"],scope["lexeme"],[2,10])|{"authority":"exact_confirmed_archive_scope",
            "role":"representative","language":"fr","word":"tendon","documented_model":None,"frequency_F":None,
            "owner_derivative_rank_exclusion":scope}
        self.assertEqual(classify(row,"new",1,{}),"owner_exact_archived_reading_not_a_derivative_contender")

    def test_latest_owner_model_choices_are_not_independent_labels(self):
        n="owner-exact-model-decisions-20261203"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(n+"-formations.jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),q["model_output_sha256"])
        rows={t["word"]:t for t in map(json.loads,raw.splitlines())}
        self.assertEqual(rows["format"]["first_component"],"-at")
        self.assertTrue(rows["format"]["stable_model"].endswith(":dimension-format:-at"))
        self.assertEqual(rows["auditory"]["first_component"],"-torius")
        self.assertTrue(rows["auditory"]["stable_model"].endswith(":auditorius"))
        self.assertTrue(q["decisions_are_not_scientific_independent_labels"])
        self.assertTrue(all(t["competing_published_chronology_retained"] and not t["frequency_transferred"] for t in rows.values()))

    def test_documented_abstineo_allomorphs_no_longer_duplicate_models(self):
        p=json.loads((HERE/"non-regression-from-6596167-receipt.json").read_text())
        self.assertEqual(p["independently_classified_accounting"]["explicit_same_scope_metadata_correction"],3)
        self.assertEqual(p["independently_classified_accounting"]["prior_F_preserved_or_tightened"],867)
        b=gzip.decompress((HERE/"abstineo-exact-local-allomorph-consolidation.jsonl.gz").read_bytes())
        r={a["word"]+"_"+a["language"]:a for a in map(json.loads,b.splitlines())}
        self.assertEqual(set(r),{"abstinent_en","abstinent_fr","astinente_it"})
        self.assertTrue(all(a["source_frequency_unchanged"] and a["membership_unchanged"] for a in r.values()))

    def test_new_documentary_packet_does_not_inherit_frequency_or_change_memberships(self):
        import tempfile
        from verified_frequency_packet import verify
        slug="native-exact-proof-v1"
        q={"archive_id":"et11:membership:1","word":"test","language":"en","family":"et11:family:test",
           "lexeme":"et11:lexeme:1","sense":"et11:sense:1","exact_archive_POS":"noun",
           "first_component":"-proof","stable_model":"stage643:model:test:en:proof",
           "reference":["https://example.org"],"frequency_transferred":False,"membership_unchanged":True,"production_changed":False}
        old={k:q[k] for k in ("word","language","family","lexeme","sense")}|{"scope":q["archive_id"],
           "role":"member","authority":"exact_confirmed_archive_scope","documented_model":None}
        def record(d,name,field,data):
            raw=(json.dumps(data)+"\n").encode()
            (d/(name+".jsonl.gz")).write_bytes(gzip.compress(raw))
            (d/(name+"-receipt.json")).write_text(json.dumps({field:sha256(raw).hexdigest(),"production_changed":False}))
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            record(d,"integrated-model-scope-evidence","scope_sha256",old)
            record(d,slug,"output_sha256",q)
            self.assertEqual(verify(d,slug),slug)
            with self.assertRaises(ValueError):verify(d,"../../outside")
            record(d,slug,"output_sha256",q|{"frequency_transferred":True})
            with self.assertRaises(ValueError):verify(d,slug)
            record(d,slug,"output_sha256",q|{"sense":"et11:sense:2"})
            with self.assertRaises(ValueError):verify(d,slug)
            record(d,"integrated-model-scope-evidence","scope_sha256",old|{"authority":"owner_excluded"})
            record(d,slug,"output_sha256",q)
            with self.assertRaises(ValueError):verify(d,slug)

    def test_named_ancient_branches_and_remaining_first_proof_census(self):
        n="latin-numbered-and-independent-lexical-branch-cohorts"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),q["output_sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(len(rows),17)
        en={r["word"]:r["first_component"] for r in rows if r["language"]=="en"}
        self.assertEqual((en["volume"],en["convolution"],en["vocation"]),("-men","con-","-tio"))
        self.assertNotIn("clamor",en)
        self.assertTrue(all(not a["membership_changed"] and a["no_frequency_imputed"] for a in rows))
        g=json.loads((HERE/"stage643-unbound-historical-readings-source-gates-receipt.json").read_text())
        self.assertEqual(sum(g["exclusive_route_counts"].values()),g["total_recoverable_scope_inventory"])
        self.assertEqual((g["archival_groups_with_first_model_initially_open"],g["total_recoverable_scope_inventory"]),(2946,5045))
        d=json.loads((HERE/"stage643-one-slot-legacy-gloss-recovery-queue-receipt.json").read_text())
        self.assertTrue(d["no_model_or_frequency_or_gloss_assignment"])
        self.assertEqual(sum(a[2] for a in d["per_language"]),d["unique_current_head_POS_single_slot_without_exact_archive_gloss"])

    def test_struct_replay_preserves_exact_preceding_committed_files(self):
        r=json.loads((HERE/"non-regression-from-c6a397f-receipt.json").read_text())
        current=json.loads((HERE/"integrated-model-scope-evidence-receipt.json").read_text())
        self.assertEqual(r["current_exact_archival_scope_sha256"],current["scope_sha256"])
        self.assertEqual(r["independently_classified_accounting"]["prior_F_preserved_or_tightened"],811)
        self.assertEqual(r["unsafe_regressions"],0)

    def test_struct_paths_use_earliest_named_latin_branch_instead_of_spelling(self):
        n="structura-independent-historical-branch-scopes"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        rows=list(map(json.loads,b.splitlines()))
        self.assertEqual(q["by_language"],{"en":13,"de":3,"fr":8,"es":14,"it":9,"ru":3})
        en={r["word"]:r for r in rows if r["language"]=="en"}
        self.assertEqual(tuple(en[k]["first_component"] for k in ("instruction","obstruction","destruction","reconstruction","infrastructure")),("in-","ob-","de-","re-","infra-"))
        self.assertEqual(en["structuralism"]["stable_model"],en["structural"]["stable_model"])
        self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in rows))
        self.assertIn("11339",q["documented_holds"])
        self.assertFalse(any(x["word"]=="costruttore" for x in rows))

    def test_struct_independent_lexical_frequency_checks_do_not_change_formula(self):
        r=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(r["exact_original_struct_lexical_frequency_intervals"],43)
        self.assertEqual(r["exact_structura_and_independent_prefix_histories"],50)
        self.assertEqual(r["independent_numeric_mismatches"],0)
        self.assertEqual(r["globally_certified_representatives"],0)

    def test_natio_and_independent_inter_branch_do_not_merge(self):
        n="natio-and-inter-exact-scope-models"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        rows=list(map(json.loads,b.splitlines()))
        en={r["word"]:r["stable_model"] for r in rows if r["language"]=="en"}
        self.assertEqual((len(rows),q["scoped_unprefixed_natio_lineage"],q["scoped_independent_between_nations_lineage"]),(25,15,10))
        self.assertEqual(en["international"],en["internationalism"])
        self.assertNotEqual(en["nationality"],en["international"])
        self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in rows))

    def test_natio_inter_original_frequencies_have_exact_lexical_scopes(self):
        r=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(r["natio_and_independent_inter_new_original_frequency_intervals"],20)
        self.assertEqual(r["natio_and_independent_inter_exact_current_histories"],25)
        it=json.loads((HERE/"italian-natio-inter-original-frequencies-receipt.json").read_text())
        self.assertIn(["internazionalismo","literal_form_matches_another_lexical_head_or_POS"],it["preserved_nonallocated_word_scopes"])
        self.assertTrue(it["proven_word_POS_not_single_sense_frequency"])

    def test_recursive_frontier_is_complete_only_for_annotated_edges(self):
        a=json.loads((HERE/"transitive-documented-model-neighbors-receipt.json").read_text())
        b=json.loads((HERE/"expanded-documentary-model-search-receipt.json").read_text())
        c=json.loads((HERE/"expanded-outside-model-neighbor-spelling-bounds-receipt.json").read_text())
        recursive=generated_rows("transitive-documented-model-neighbors")
        merged=generated_rows("expanded-documentary-model-search")
        followed=generated_rows("expanded-outside-model-neighbor-spelling-bounds")
        self.assertEqual((a["fixed_language_editions"],a["candidates"]),(6,len(recursive)))
        reconstructed=Counter()
        for row in merged:
            direct=bool(row["exact_dictionary_loci"])
            transitive=bool(row.get("transitive_documentary_loci"))
            self.assertTrue(direct or transitive)
            if direct and transitive:key="matched_direct_and_transitive"
            elif direct:key="direct_only_already_seeded_or_gate_different"
            else:key="only_in_recursive_or_classical_alias_scan"
            reconstructed[key]+=1
        self.assertEqual(b["discovery_by_gate"],dict(reconstructed))
        self.assertEqual((b["all_explicit_discovery_routes"],c["outside_archival_candidate_rows"]),(len(merged),len(followed)))
        self.assertEqual(b["transitive_sha256"],a["output_sha256"])
        self.assertEqual(c["frequency_sources_reconciled"],23)
        self.assertTrue(a["unannotated_routes_still_open"])
        self.assertEqual((b["model_pools_closed"],c["final_representatives"]),(0,0))
    def test_DiCCA_complete_historical_witnesses_do_not_act_as_memberships(self):
        a=json.loads((HERE/"spanish-dicca-current-scope-index-witnesses-receipt.json").read_text())
        self.assertEqual((a["pages_retrieved"],a["all_publisher_lexical_ids_seen"],a["lexical_witness_routes"]),(348,6958,191))
        self.assertEqual(a["new_model_assignments"],0)
        v=json.loads((HERE/"spanish-dicca-attested-first-models-receipt.json").read_text())
        x=gzip.decompress((HERE/"spanish-dicca-attested-first-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(x).hexdigest(),v["output_sha256"])
        q={z["word"]:z for z in map(json.loads,x.splitlines())}
        self.assertEqual(len(q),68)
        self.assertEqual(q["intervención"]["stable_model"],q["intervenir"]["stable_model"])
        self.assertNotEqual(q["contracción"]["stable_model"],q["distracción"]["stable_model"])
        self.assertTrue(all(not z["normative_membership_changed"] and not z["model_pool_closed"] for z in q.values()))
    def test_original_case_POS_corpus_profiles_stay_below_approved_spelling(self):
        d=json.loads((HERE/"german-pfeifer-serial-dlex-scoped-frequencies-receipt.json").read_text())
        s=json.loads((HERE/"spanish-dicca-corpus-lexeme-frequencies-receipt.json").read_text())
        self.assertEqual((d["bounded_German_scopes"],s["scoped_CORPES_profiles"]),(29,67))
        self.assertEqual(d["review_states"]["multiple_or_missing_current_matching_lexical_heads"],7)
        for label,r,f in [("german-pfeifer-serial-dlex-scoped-frequencies",d,"individual_sense_frequency"),
                          ("spanish-dicca-corpus-lexeme-frequencies",s,"frequency_is_sense_specific")]:
            raw=gzip.decompress((HERE/(label+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
            self.assertTrue(all(not x[f] for x in map(json.loads,raw.splitlines())))
    def test_expanded_Italian_literal_head_and_original_corpus_gates(self):
        a=json.loads((HERE/"italian-treccani-classical-and-local-exact-models-receipt.json").read_text())
        f=json.loads((HERE/"italian-treccani-expanded-typed-frequencies-receipt.json").read_text())
        self.assertEqual((a["scopes"],f["exact_positive_lexical_lanes"]),(94,76))
        self.assertEqual(len(f["preserved_nonallocated_word_scopes"]),18)
        b=gzip.decompress((HERE/"italian-treccani-classical-and-local-exact-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        q={p["word"]:p for p in map(json.loads,b.splitlines())}
        self.assertEqual(q["attivare"]["stable_model"],q["attivo"]["stable_model"])
        self.assertEqual(q["comporre"]["stable_model"],q["composizione"]["stable_model"])
        self.assertNotEqual(q["distruggere"]["stable_model"],q["costruire"]["stable_model"])
    def test_Italian_competitors_are_separated_by_documented_frequency_or_a_different_model(self):
        a=json.loads((HERE/"italian-costrittivo-bounded-competitor-receipt.json").read_text())
        b=json.loads((HERE/"italian-ricostringere-other-model-boundary-receipt.json").read_text())
        self.assertEqual(len(a["ipm_by_source"]),3)
        c=[q for q in map(json.loads,gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes()).splitlines()) if q["model"]==a["model"]][0]
        self.assertLess(a["F"][1],c["verified_floor"])
        by={p["key"]:p for p in c["observed_outside_candidates"]}
        self.assertEqual(by["ricostringere"]["documented_separate_model"],b["verified_other_first_model"])
        self.assertFalse(by["ricostringere"]["can_overtake_current_floor"])
        self.assertIsNone(c["final_representative"])
        self.assertFalse(c["global_candidate_inventory_closed"])
    def test_later_English_BNC_evidence_is_bounded_not_zero_filled(self):
        q=json.loads((HERE/"bnc-new-English-lexical-doc-lower-frequencies-receipt.json").read_text())
        x=gzip.decompress((HERE/"bnc-new-English-lexical-doc-lower-frequencies.jsonl.gz").read_bytes())
        self.assertEqual(sha256(x).hexdigest(),q["output_sha256"])
        self.assertEqual((q["later_English_lexeme_positive_doc_floors"],q["document_count"]),(18,42))
        self.assertTrue(all(a["F"][0]>0 and a["no_full_lexeme_or_specific_sense_IPM_asserted"] for a in map(json.loads,x.splitlines())))
    def test_complete_Italian_retrieval_can_fail_without_automatic_formation(self):
        x=json.loads((HERE/"it-treccani-exact-priority-articles.full-receipt.json").read_text())
        self.assertEqual(x["priority_heads_attempted"],984)
        self.assertEqual(x["outcomes"]["exact_current_publisher_article"],818)
        self.assertEqual(x["new_model_assignments"],0)
    def test_full_French_named_paths_and_original_IPM_are_current_reading_scoped(self):
        a=json.loads((HERE/"french-tlfi-full-classical-formation-paths-receipt.json").read_text())
        b=json.loads((HERE/"french-tlfi-full-original-lexeme-frequencies-receipt.json").read_text())
        self.assertEqual((a["exact_recognized_French_current_scopes"],b["verified_original_French_scopes"]),(50,50))
        self.assertEqual(a["hold_diagnostics"]["exact_parent_established_in_separate_serial_lane"],2)
        x=gzip.decompress((HERE/"french-tlfi-full-original-lexeme-frequencies.jsonl.gz").read_bytes())
        self.assertEqual(sha256(x).hexdigest(),b["output_sha256"])
        self.assertTrue(all(not r["sense_frequency_asserted"] and r["F"][0]>0 for r in map(json.loads,x.splitlines())))
    def test_portable_archived_carrying_reading_keeps_membership_but_not_mixed_frequency(self):
        data=gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
        p=next(q for q in map(json.loads,data.splitlines()) if q["scope"]=="et11:membership:9265")
        self.assertEqual(p["authority"],"exact_confirmed_archive_scope")
        self.assertEqual(p["gloss"],"Que l’on peut porter et déplacer facilement.")
        self.assertEqual(p["documented_model"],"stage643:model:port:fr:native-suffix:capacity:-able")
        self.assertEqual(p["documented_first_component"],"-able")
        self.assertIsNone(p["frequency_F"])
        self.assertFalse(p["lexical_frequency_lanes"])
        self.assertTrue(any("https://www.dictionnaire-academie.fr/article/A9P3452" in e["source"] for e in p["evidence_locators"]))

    def test_reconciled_serial_and_historical_prefix_sources_do_not_replace_membership(self):
        def receipt(name):
            v=json.loads((HERE/(name+"-receipt.json")).read_text())
            raw=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),v["output_sha256"])
            self.assertFalse(v["production_changed"])
            return v
        x=receipt("independently-reviewed-source-role-model-deltas")
        self.assertEqual(x["prior_French_classical_scopes_independently_screened"],51)
        self.assertEqual(x["accepted_scope_deltas"],54)
        self.assertEqual(x["candidate_role_states"]["independent_publisher_corrected_intermediate_but_same_first_component"],6)
        self.assertEqual({k["word"] for k in x["held_source_roles"]},{"vocaliste","portabilité","reportero"})
        self.assertTrue(x["unmodified_archive_and_original_spelling_frequency"])
        p=receipt("known-classical-prefix-direct-archived-scopes")
        self.assertEqual(p["exact_direct_historical_prefix_scopes"],16)
        self.assertEqual(set(p["languages"]),{"de","en","es","fr","it","ru"})
        for name,key,value in (
            ("french-source-role-reconciled-original-frequencies","verified_original_French_scopes",17),
            ("italian-original-subtitle-frontier-predicate-frequencies","exact_scoped_Italian_original_predicate_lower_frequency_profiles",5),
            ("bnc-document-reconciled-serial-source-lexical-floors","joint_original_positive_POS_lower_bounds",12),
            ("bnc-document-strict-prefix-supplement-lexical-floors","joint_original_positive_POS_lower_bounds",2)):
            self.assertEqual(receipt(name)[key],value)

    def test_independent_prefix_and_corroborated_later_suffix_never_use_a_similar_meaning(self):
        def read(name):
            p=json.loads((HERE/(name+"-receipt.json")).read_text())
            b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
            return p,{x["word"]:x for x in map(json.loads,b.splitlines())}
        p,v=read("verified-second-wave-independent-prefix-histories")
        self.assertEqual((p["archived_prefix_frontier"],p["confirmed_distinct_scope_histories"]),(32,11))
        self.assertEqual(v["ricostruire"]["stable_model"],v["ricostruzione"]["stable_model"])
        self.assertEqual(v["straordinario"]["first_component"],"extra-")
        self.assertEqual(v["straordinario"]["surface_prefix"],"stra-")
        self.assertNotIn("redistribuzione",v)  # a variant, not a distinct lexeme
        q,w=read("verified-serial-second-wave-archive-histories")
        self.assertEqual(set(w),{"pédalage","localización","mentalistic"})
        self.assertIn("localizador",{a["word"] for a in q["held"]})
        self.assertTrue(all(x["membership_unchanged"] and not x["frequency_transferred"]
                            for x in [*v.values(),*w.values()]))

    def test_frequency_only_English_frontier_begins_with_a_frozen_45_head_selection(self):
        name="bnc-document-unresolved-English-frontier-floors"
        p=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        self.assertEqual((p["attempted_unique_normalized_lexical_heads"],p["joint_original_positive_POS_lower_bounds"]),(45,2))
        vals={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual({k:v["number_of_labeled_words_safe_lower"] for k,v in vals.items()},{"sanitary":16,"sanity":7})
        self.assertTrue(all(v["source_full_lexeme_or_sense_freq_not_asserted"] for v in vals.values()))

    def test_primary_scoped_French_classical_history_and_Italian_unigroup_POS(self):
        def read(name):
            p=json.loads((HERE/(name+"-receipt.json")).read_text())
            b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
            return p,{x["word"]:x for x in map(json.loads,b.splitlines())}
        p,d=read("french-classical-formation-frontier-reconciled")
        f,y=read("french-classical-formation-frontier-original-frequencies")
        self.assertEqual(p["new_exact_French_scope_histories"],7)
        self.assertEqual(set(d),set(y))
        self.assertEqual(d["injection"]["first_component"],"in-")
        self.assertEqual(d["stabilité"]["first_component"],"-bilis")
        self.assertEqual(d["déportation"]["stable_model"],"stage643:model:port:fr:prefix:away:de")
        self.assertTrue(all(not r["sense_frequency_asserted"] for r in y.values()))
        p,v=read("italian-unresolved-original-frequency-profiles")
        self.assertEqual(set(v),{"fratturare"})
        self.assertEqual(v["fratturare"]["exact_pos"],"verb")
        self.assertEqual(len(p["preserved_nonallocated_word_scopes"]),13)

    def test_BNC_second_disjoint_document_controls_and_exact_wordform_floors(self):
        def read(name):
            p=json.loads((HERE/(name+"-receipt.json")).read_text())
            b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
            return p,list(map(json.loads,b.splitlines()))
        p,v=read("bnc-second-disjoint-document-links")
        self.assertEqual((p["prior_links"],len(v)),(3270,2234))
        self.assertTrue(p["no_frequency_transferred"])
        self.assertEqual(len({x["legacy_proxy"] for x in v}),2234)
        self.assertEqual(len({x["document"] for x in v}),2234)
        self.assertTrue(all(x["new_disjoint_controls_agree"]-x["max_nonmatching_legacy_count"]>=10
            and 100*x["new_disjoint_controls_agree"]>=90*x["new_disjoint_controls_present"]
            and x["target_wordform_identity_must_still_be_reproduced"] for x in v))
        a,b={},{}
        for name in ("bnc-document-unresolved-English-frontier-floors","bnc-document-wordform-reconciled-lexical-floors"):
            for x in read(name)[1]:a[x["scope"]]=x["number_of_labeled_words_safe_lower"]
            p,rows=read(name+"-plus-disjoint-witnesses")
            self.assertEqual(p["total_anchored_documents_with_exact_joins"],2908)
            for x in rows:
                k=x["scope"];n=x["number_of_labeled_words_safe_lower"]
                self.assertTrue(x["source_full_lexeme_or_sense_freq_not_asserted"])
                self.assertEqual(b.get(k,n),n)
                b[k]=n
        self.assertEqual((len(a),len(b),len(set(b)-set(a))),(80,96,16))
        self.assertTrue(all(b[k]>n for k,n in a.items()))

    def test_negative_inhabitable_does_not_inherit_the_positive_latin_homograph(self):
        p="three-publisher-prefix-history-proofs"
        proof=json.loads((HERE/(p+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(p+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),proof["output_sha256"])
        cases={x["word"]:x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(cases["inhabitable"]["stable_model"],"stage643:model:habit:fr:prefix:negative:in")
        self.assertEqual([v[1] for v in cases["inhabitable"]["reference"] if isinstance(v,list)],["n23410","n23411"])
        self.assertEqual(set(cases),{"inhabitable","réaction","compassione"})

    def test_numbered_ancestor_history_carries_the_earlier_component(self):
        label="classical-numbered-ancestor-roles"
        p=json.loads((HERE/(label+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(label+".jsonl.gz")).read_bytes())
        pairs={(q["language"],q["word"]):q for q in map(json.loads,b.splitlines())}
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        self.assertEqual(len(pairs),8)
        self.assertEqual(pairs["en","event"]["first_component"],"ex-")
        self.assertEqual(pairs["it","stazionario"]["stable_model"],"stage643:model:st:it:latin-pivot:statio")
        self.assertEqual(pairs["en","suspension"]["reference"][-1][-1],["I","B","3"])
        self.assertTrue(p["unlinked_donors_not_promoted"])

    def test_scoped_concedere_key_change_keeps_original_lexical_F(self):
        label="verified-concedere-classical-prefix-roles"
        p=json.loads((HERE/(label+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(label+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        self.assertEqual((p["confirmed_scoped_readings"],p["metadata_key_corrections"]),(9,1))
        r=list(map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines()))
        c=next(x for x in r if x["scope"]=="et11:membership:2515")
        self.assertEqual(c["authority"],"exact_confirmed_archive_scope")
        self.assertEqual(c["documented_model"],"stage643:model:ced:it:prefix:intensive:con")
        self.assertEqual(c["frequency_F"],[34.21741271620125,62.17862733013855])
        self.assertEqual(c["lexical_frequency_lanes"][0]["superseded_experimental_prefix_function_key"],"stage643:model:ced:it:prefix:together:con")
        self.assertTrue(all(x["preserve_existing_scoped_lexical_F"] for x in map(json.loads,b.splitlines())))

    def test_shared_exact_classical_roles_do_not_transfer_frequency_between_languages(self):
        p=json.loads((HERE/"multilingual-shared-numbered-ancestor-histories-receipt.json").read_text())
        b=gzip.decompress((HERE/"multilingual-shared-numbered-ancestor-histories.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        r=list(map(json.loads,b.splitlines()))
        self.assertEqual((len(r),len({q["common_classical_proof_scope"] for q in r})),(22,5))
        self.assertEqual({x["language"] for x in r},{"en","de","es","fr","it"})
        self.assertTrue(all(x["no_cross_language_frequency_transfer"] and x["membership_unchanged"] for x in r))
        self.assertIn("German chemical Suspension",p["omitted_unresolved_cross_sense_examples"])
        for n,k,v in (
            ("french-shared-numbered-histories-original-frequencies","verified_original_French_scopes",4),
            ("italian-shared-numbered-histories-original-frequencies","exact_positive_lexical_lanes",5),
            ("spanish-german-shared-numbered-histories-original-frequencies","exact_independent_source_PoS_lanes",9),
        ):
            a=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(a[k],v)

    def test_touch_and_wetting_homographs_do_not_merge_or_create_new_suffix_model(self):
        n="contactus-contagio-shared-first-history"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        r=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(r),15)
        self.assertEqual(len({x["language"] for x in r}),6)
        self.assertEqual(q["guarded_classical_homograph_not_used"],"n10825")
        self.assertTrue(all(x["first_component"]=="con-" and x["preserved_archive_scope"] for x in r))
        p={x["word"]:x for x in r if x["language"]=="en"}
        self.assertEqual(p["contact"]["stable_model"],p["contagious"]["stable_model"])
        self.assertNotEqual(p["contact"]["separately_preserved_intermediate_lineage"],p["contagious"]["separately_preserved_intermediate_lineage"])
        self.assertNotIn("contactar",{x["word"] for x in r})
        for n,k,c in (
           ("french-contact-lineage-original-frequencies","verified_original_French_scopes",3),
           ("italian-contact-lineage-original-frequencies","exact_positive_lexical_lanes",1),
           ("spanish-german-contact-lineage-original-frequencies","exact_independent_source_PoS_lanes",4),
           ("russian-contact-lineage-original-frequencies","positive_exact_lexical_F_scopes",1),
           ("bnc-document-contact-lineage-lexical-floors-plus-disjoint-witnesses","joint_original_positive_POS_lower_bounds",3),
        ):
            r=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(r[k],c)

    def test_scrib_prefix_cases_keep_form_only_and_borrowing_boundaries(self):
        n="scrib-explicit-prefix-recipient-histories"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        r=list(map(json.loads,b.splitlines()))
        self.assertEqual((len(r),len({x["language"] for x in r})),(12,6))
        self.assertEqual({x["first_component"] for x in r},{"prae-","in-","trans-"})
        self.assertTrue(all(x["membership_unchanged"] for x in r))
        self.assertTrue(all(x["word"] not in {"conscript","prescritto"} for x in r))
        for n,k,c in (
            ("french-scrib-explicit-prefix-original-frequencies","verified_original_French_scopes",1),
            ("italian-scrib-explicit-prefix-original-frequencies","exact_positive_lexical_lanes",1),
            ("spanish-german-scrib-explicit-prefix-original-frequencies","exact_independent_source_PoS_lanes",4),
            ("russian-scrib-explicit-prefix-original-frequencies","positive_exact_lexical_F_scopes",2),
            ("bnc-document-scrib-explicit-prefix-lexical-floors-plus-disjoint-witnesses","joint_original_positive_POS_lower_bounds",1),
        ):
            v=json.loads((HERE/(n+"-receipt.json")).read_text())
            self.assertEqual(v[k],c)

    def test_adjacency_cache_preserves_raw_donor_and_rebuilds_invalid_bytes(self):
        from tempfile import TemporaryDirectory
        from transitive_adjacency_cache import collect
        from cached_direct_neighbor_queries import select_direct
        from audit_transitive_documented_neighbors import alias
        donor=("la","coniectio")
        extra=("la","conjectio")
        head=("en","conjection")
        k=alias(*donor)
        graph={k:[(head,"Conjection","noun",9,"a"*64,(0,1),donor,0,"cross_language_source:bor",""),
                   (head,"Conjection","noun",9,"a"*64,(0,1),extra,1,"cross_language_source:der","")]}
        metrics=dict(original_lines=12,explicit_edges=2,distinct_explicit_ancestor_forms=1)
        called=[]
        def build(*args):
            called.append(args)
            return graph,metrics
        with TemporaryDirectory() as tmp:
            d=Path(tmp);source=d/"source";source.write_bytes(b"frozen input");pin=sha256(source.read_bytes()).hexdigest()
            cache=d/"replay"
            for replica in range(2):
                g,m=collect("en",source,pin,12,cache,build,"test-revision")
                self.assertEqual((dict(g),m),(graph,metrics))
                r=select_direct({donor:{"m"}},g)
                self.assertEqual(r["m","Conjection","noun"][0][-1],[(0,"la","coniectio","cross_language_source:bor","")])
            self.assertEqual(len(called),1)
            next(cache.glob("*.jsonl.gz")).write_bytes(b"corrupt local cache")
            self.assertEqual(collect("en",source,pin,12,cache,build,"test-revision")[1],metrics)
            self.assertEqual(len(called),2)
            source.write_bytes(b"wrong input")
            with self.assertRaises(ValueError):
                collect("en",source,pin,12,cache,build,"test-revision")

    def test_six_edition_cached_and_uncached_routes_match_pinned_bytes(self):
        t=json.loads((HERE/"stage643-pinned-adjacency-cache-parity-receipt.json").read_text())
        d=json.loads((HERE/"stage643-direct-adjacency-cache-parity-receipt.json").read_text())
        self.assertEqual(t["fixed_language_editions"],6)
        self.assertEqual((t["explicit_edges"],t["original_dictionary_rows"]),(433495,4156600))
        self.assertEqual(t["baseline_uncompressed_sha256"],t["cached_uncompressed_sha256"])
        self.assertEqual(d["baseline_direct_candidate_sha256"],d["reused_direct_candidate_sha256"])
        self.assertEqual(d["exact_candidate_routes"],939)
        self.assertFalse(t["production_changed"] or d["production_changed"])

    def test_exact_cross_recipient_pivot_does_not_overwrite_pending_auditory_or_mix_POS(self):
        name="cross-recipient-pinned-latent-classical-pivots"
        p=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),p["output_sha256"])
        r={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(len(r),10)
        self.assertEqual(set(p["documented_holds"]),{"664","4292"})
        self.assertNotIn("auditory",r)
        self.assertEqual(r["structure"]["exact_archive_POS"],"verb")
        self.assertTrue(all(x["all_senses_do_not_share_frequency"] and x["membership_unchanged"] for x in r.values()))
        z=json.loads((HERE/"bnc-document-cross-recipient-pivots-lexical-floors-plus-disjoint-witnesses-receipt.json").read_text())
        self.assertEqual((z["attempted_unique_normalized_lexical_heads"],z["joint_original_positive_POS_lower_bounds"]),(4,1))

    def test_current_receipts_verify_prior_signed_archival_scopes_and_frequencies(self):
        x=json.loads((HERE/"non-regression-from-80a1dd2-receipt.json").read_text())
        y=json.loads((HERE/"non-regression-from-5a719b4-receipt.json").read_text())
        k=json.loads((HERE/"integrated-model-scope-evidence-receipt.json").read_text())
        self.assertEqual(x["current_exact_archival_scope_sha256"],k["scope_sha256"])
        self.assertEqual(y["current_exact_archival_scope_sha256"],k["scope_sha256"])
        self.assertEqual(x["independently_classified_accounting"]["prior_F_preserved_or_tightened"],784)
        self.assertEqual(y["independently_classified_accounting"]["explicit_same_scope_metadata_correction"],1)
        self.assertEqual(x["unsafe_regressions"]+y["unsafe_regressions"],0)

    def test_open_proof_recovery_counts_classify_all_archival_groups_once(self):
        q=json.loads((HERE/"stage643-exclusive-outstanding-evidence-receipt.json").read_text())
        r=q["mutually_exclusive_first_blocker_counts"]
        self.assertEqual(sum(r.values()),4362)
        groups=generated_rows("stage643-exclusive-outstanding-evidence")
        self.assertEqual(r,dict(Counter(g["first_actual_blocker"] for g in groups)))
        self.assertEqual(len({g["old_model"] for g in groups}),4362)
        for g in groups:
            reasons=g["first_actual_blocker"]
            if reasons=="earliest_model_documentation_needed":
                self.assertTrue(g["scopes_awaiting_current_formative_proof"])
            if reasons=="original_lexeme_frequency_unresolved":
                self.assertTrue(g["scopes_awaiting_typed_frequency_proof"])
                self.assertFalse(g["scopes_awaiting_current_formative_proof"])
        self.assertTrue(q["counts_descriptive_not_independent_quality_or_final_closure"])
    def test_shared_old_branch_never_treats_comparison_as_the_first_ancestor(self):
        v=json.loads((HERE/"verified-shared-classical-model-paths-receipt.json").read_text())
        d=gzip.decompress((HERE/"verified-shared-classical-model-paths.jsonl.gz").read_bytes())
        self.assertEqual(sha256(d).hexdigest(),v["output_sha256"])
        self.assertEqual(v["by_language"],{"fr":8,"it":38,"de":6})
        r={p["word"]:p for p in map(json.loads,d.splitlines())}
        self.assertEqual(r["émotion"]["stable_model"],"stage643:model:mov:fr:prefix:out:ex")
        self.assertEqual(r["Modell"]["first_component"],"-ulus")
        q={a["word"]:a for a in map(json.loads,gzip.decompress((HERE/"tlfi-historical-source-role-audit.jsonl.gz").read_bytes()).splitlines())}
        self.assertEqual(q["émotion"]["nonredistributed_source_tokens"][0]["status"],"comparative_lexeme_historical_origin_not_direct_donor")
        self.assertTrue(all(not z["normative_membership_changed"] for z in r.values()))
    def test_original_FS_then_P_and_affix_arithmetic_on_clearly_separate_controls(self):
        r=json.loads((HERE/"stage643-F-before-P-and-affix-control-receipt.json").read_text())
        self.assertEqual(r["verifications"]["interval_control_scenarios"],256)
        self.assertEqual(r["verifications"]["aggregate_affix_original_source_order_controls"],1)
        self.assertTrue(r["true_open_stage643_models_not_assigned_A_or_P"])
        self.assertTrue(r["synthetic_and_existing_fixture_only"])
    def test_prior_archival_scope_does_not_enter_development_from_held_partition(self):
        d=json.loads((HERE/"stage643-validation-partition-protection-witnesses-receipt.json").read_text())
        self.assertEqual(d["exact_older_held_validation_derivative_scopes"],1437)
        self.assertEqual(d["current_no_working_admissibility_claim_scopes"],6020)
        self.assertTrue(d["evaluation_partition_not_used_to_train_or_assign_models"])
        self.assertFalse(d["scientific_independent_test_accessed"])
    def test_prior_display_alignment_is_diagnostic_not_independent_gold(self):
        d=json.loads((HERE/"owner-display-stage643-model-reconciliation-receipt.json").read_text())
        self.assertEqual((d["earlier_numbered_family_headings"],d["exact_aligned_with_current_first_model"]),(180,629))
        self.assertEqual(d["current_documentary_models_with_several_earlier_listed_words"],0)
        self.assertTrue(d["earlier_listed_representative_rows_not_independent_gold"])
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

    def test_russian_tag_reconciliation_keeps_merged_or_unobserved_counts_separate(self):
        s=SOURCES["rnc"]
        rows=[(1,"v",36),(2,"s",72)]
        full=rounded_ipm(108,s["denominator"])
        x=allocate("rnc",s,rows,full,"verb")
        self.assertEqual(x["measured_tag_count"],36)
        self.assertEqual(x["source_status"],"narrower_tag_observation")
        self.assertFalse(x["sense_ipm_certified"])
        x=allocate("rnc",s,rows,full,"adv")
        self.assertIsNone(x["measured_tag_ipm"])
        self.assertEqual(x["source_status"],"requested_tag_unobserved_in_literal_rows")
        x=allocate("rnc",s,[(1,"a",108)],full,"adv")
        self.assertEqual(x["source_status"],"merged_adjective_adverb_bin_only")
        self.assertFalse(x["standalone_lexeme_ipm_certified"])
        self.assertIsNone(allocate("rnc",s,rows,Decimal(111),"verb")["measured_tag_ipm"])

    def test_actual_russian_original_receipts(self):
        r=json.loads((HERE/"sharoff-ru-pos-receipt.json").read_text())
        raw=gzip.decompress((HERE/"sharoff-ru-pos-scope-observations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["sha256_decompressed_jsonl"])
        self.assertEqual(len(raw.splitlines()),1656)
        self.assertEqual(r["sources"]["rnc"]["aggregate_reconciliations"]["all_literal_positive_rows"],52379)
        self.assertEqual(r["sources"]["ruwac"]["aggregate_reconciliations"]["unreconciled_approved_aggregate"],475)
        rows=list(map(json.loads,raw.splitlines()))
        self.assertTrue(all(not x["sense_ipm_certified"] and not x["standalone_lexeme_ipm_certified"] for x in rows))
        self.assertEqual(sum(x["source_status"]=="narrower_tag_observation" and x["word"]=="соло" for x in rows),2)

    def test_integrated_scope_authority_and_documentary_controls(self):
        r=json.loads((HERE/"integrated-model-scope-evidence-receipt.json").read_text())
        raw=gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["reviewed_bindings_sha256"])
        self.assertEqual(r["archives"],13240)
        self.assertEqual(r["archived_model_pools"],4362)
        rows={x["word"]:x for x in map(json.loads,raw.splitlines()) if x["language"]=="en"}
        self.assertNotEqual(rows["animation"]["documented_model"],rows["animator"]["documented_model"])
        self.assertEqual(rows["flexible"]["documented_model"],rows["flexibility"]["documented_model"])
        self.assertGreater(rows["flexible"]["frequency_F"][0],0)
        self.assertFalse(rows["flexible"]["frequency_is_sense_specific"])
        owners=[x for x in map(json.loads,raw.splitlines()) if x["owner"]]
        self.assertEqual(len(owners),6)
        self.assertEqual(sum(x["authority"]=="owner_accepted" for x in owners),1)
        self.assertTrue(all(x["final_representative"] is None for x in owners))
        self.assertEqual(frequency_hull([{"F":[1,20]},{"F":[7,15]}]),[7,15])
        with self.assertRaises(ValueError):
            frequency_hull([{"F":[1,2]},{"F":[7,15]}])

    def test_classical_first_formation_uses_documentary_pivot_not_suffix(self):
        self.assertEqual(stated_parents("flexus, from flecto"),("flexus","flecto"))
        self.assertEqual(stated_parents("id."),())
        self.assertEqual(stated_parents("probably from porto"),())
        r=json.loads((HERE/"certified-classical-first-formations-receipt.json").read_text())
        raw=gzip.decompress((HERE/"certified-classical-first-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        a={(x["language"],x["word"]):x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(a["it","finale"]["stable_model"],a["it","finalità"]["stable_model"])
        self.assertNotEqual(a["en","native"]["stable_model"],a["en","nature"]["stable_model"])
        self.assertEqual(a["en","native"]["stable_model"],a["en","nativity"]["stable_model"])
        self.assertNotEqual(a["en","audition"]["stable_model"],a["en","auditor"]["stable_model"])
        self.assertNotIn(("fr","nombreux"),a)
        self.assertNotIn(("en","auditory"),a)
        self.assertTrue(all(x["representative"] is None for x in a.values()))
        self.assertEqual(len(a),r["first_component_scopes"])

    def test_wac_recovery_and_open_priority_model_frontiers(self):
        w=json.loads((HERE/"wacky-public-source-receipt.json").read_text())
        self.assertEqual(w["sources"]["it"]["spelling_aggregates_reconciled"],115937)
        self.assertEqual(w["sources"]["fr"]["spelling_aggregates_reconciled"],119651)
        self.assertIsNone(w["sources"]["en"]["approved_denominator_reconstructed"])
        self.assertIsNone(w["sources"]["de"]["approved_denominator_reconstructed"])
        self.assertEqual(w["approved_frequency_changes"],0)
        v=json.loads((HERE/"itwac-typed-view-receipt.json").read_text())
        raw=gzip.decompress((HERE/"itwac-typed-research-only.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),v["outcome_sha256"])
        x={q["word"]:q for q in map(json.loads,raw.splitlines())}
        noun=lambda a:next(x for x in a["outside_source_positive_POS_research"] if x["pos"]=="noun")
        self.assertGreater(noun(x["finalità"])["corpus_typed_form_count_excluding_ambiguous_surface_forms"],
                           noun(x["finale"])["corpus_typed_form_count_excluding_ambiguous_surface_forms"])
        self.assertEqual(v["approved_lexeme_allocations_granted"],0)
        f=json.loads((HERE/"model-frontier-search-receipt.json").read_text())
        raw=gzip.decompress((HERE/"model-frontier-search-focused.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),f["focused_rows_sha256"])
        self.assertEqual(f["source_search_pairs_reviewed"],21892)
        x={q["word"]:q for q in map(json.loads,raw.splitlines()) if q["family"]=="fin"}
        self.assertEqual(x["finalista"]["article_pivot_options"][0]["structural_templates"][0][2],"finale")
        self.assertIsNone(x["finalista"]["model_assignment"])
        self.assertFalse(x["finalista"]["accepted_membership"])
        self.assertEqual(f["closed_model_pools"],0)

    def test_localized_proofs_and_actual_f_decimal_oracle(self):
        l=json.loads((HERE/"localized-model-reading-audit-receipt.json").read_text())
        self.assertEqual(l["exact_original_localized_scope_anchors"],704)
        raw=gzip.decompress((HERE/"exact-localized-source-locators.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),l["compact_source_slot_sha256"])
        self.assertTrue(all(x["cited_source_slots"] for x in map(json.loads,raw.splitlines())))
        h=json.loads((HERE/"localized-classical-first-formations-receipt.json").read_text())
        self.assertEqual(h["documented_first_component_scopes"],13)
        self.assertEqual(h["final_representatives"],0)
        t=json.loads((HERE/"independent-actual-frequency-receipt.json").read_text())
        self.assertEqual(t["scopes"],json.loads((HERE/"experimental-model-index-acceptance-audit.json").read_text())["exact_lexical_frequency_scopes"])
        self.assertEqual(t["mismatches"],0)
        m=json.loads((HERE/"exact-legacy-model-topology-receipt.json").read_text())
        self.assertEqual(m["observed_conflicts"],8)
        legacy=map(json.loads,gzip.decompress((HERE/"exact-legacy-model-topology-checks.jsonl.gz").read_bytes()).splitlines())
        case=next(x for x in legacy if {q["word"] for q in x["exact_scopes"]}=={"animation","animator"})
        self.assertEqual({x["word"] for x in case["exact_scopes"]},{"animation","animator"})
        self.assertTrue(case["already_separated_in_frozen_snapshot"])

    def test_old_romance_citations_and_conservative_frontier_triage(self):
        d=json.loads((HERE/"romance-cited-reading-receipt.json").read_text())
        self.assertEqual(d["exact_new_romance_scope_slots"],2297)
        d=json.loads((HERE/"romance-classical-first-formations-receipt.json").read_text())
        raw=gzip.decompress((HERE/"romance-classical-first-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),d["output_sha256"])
        self.assertEqual(len(raw.splitlines()),32)
        self.assertTrue(all(not x["model_pool_closed"] for x in map(json.loads,raw.splitlines())))
        r=json.loads((HERE/"model-frequency-frontier-priorities-receipt.json").read_text())
        raw=gzip.decompress((HERE/"model-frequency-frontier-priorities.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(r["documentary_model_keys_examined"],len({x["model"] for x in rows}))
        self.assertEqual(r["positive_floor_groups"],sum(x["verified_positive_F_floor"]>0 for x in rows))
        self.assertGreaterEqual(r["bounded_out_scope_model_pairs"],151)
        self.assertTrue(all(x["final_representative"] is None for x in rows))

    def test_original_dictionary_and_serial_derivation_non_regression(self):
        d=json.loads((HERE/"original-english-source-readings-receipt.json").read_text())
        self.assertEqual(d["inspected_unbound_scopes"],2099)
        self.assertEqual(d["exact_original_english_scopes"],0)
        self.assertFalse(d["frequency_transferred"])
        m=json.loads((HERE/"morphynet-model-continuity-receipt.json").read_text())
        self.assertEqual(m["same_family_bound_word_and_pos_pairs"],2028)
        self.assertEqual(m["relevant_scoped_relations"],66)
        x=json.loads((HERE/"documented-serial-morphynet-formations-receipt.json").read_text())
        raw=gzip.decompress((HERE/"documented-serial-morphynet-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),x["output_sha256"])
        result={r["word"]:r for r in map(json.loads,raw.splitlines())}
        self.assertEqual(result["temporarily"]["base"],"temporary")
        self.assertEqual(result["temporarily"]["first_component"],"-arius")
        self.assertEqual(result["temporarily"]["second_suffix"],"ly")
        self.assertNotIn("auditory",result)
        self.assertEqual(len(result),13)
        t=json.loads((HERE/"bnc-original-surface-receipt.json").read_text())
        self.assertEqual(t["approved_comparison_counts"]["one_literal_raw_row_replays_approved_spelling_amount"],57919)
        self.assertEqual(t["new_exact_lexeme_allocations"],0)

    def test_independent_root_prefix_priority_and_positive_only_pos_bounds(self):
        from verify_serial_morphological_chains import explicit_independent_prefix
        self.assertIsNone(explicit_independent_prefix({"etymology_text":"Borrowed from Latin. Equivalent to in- + formal."},"en","formal","in"))
        self.assertIsNotNone(explicit_independent_prefix({"etymology_text":"From in- + formal."},"en","formal","in"))
        d=json.loads((HERE/"documented-historical-negative-prefixes-receipt.json").read_text())
        self.assertEqual(d["exact_derived_scopes"],4)
        p=json.loads((HERE/"documented-serial-morphynet-formations-receipt.json").read_text())
        self.assertEqual(p["verified_root_prefix_scope_count"],6)
        raw=gzip.decompress((HERE/"reconciled-positive-POS-scope-ceilings.jsonl.gz").read_bytes())
        r=json.loads((HERE/"reconciled-positive-POS-scope-ceilings-receipt.json").read_text())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        self.assertEqual(r["strict_weighted_F_upper_reductions"],491)
        self.assertEqual(r["independently_verified_POS_F_bounds"],524)
        self.assertTrue(all(not x["standalone_lexeme_frequency_lower_proven"] and not x["sense_frequency_asserted"] for x in map(json.loads,raw.splitlines())))

    def test_reviewed_lexemes_earn_positive_model_competition_floors(self):
        r=json.loads((HERE/"reviewed-typed-exact-lexeme-frequency-receipt.json").read_text())
        raw=gzip.decompress((HERE/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(len(rows),148)
        self.assertEqual(r["corpus_scope_by_language"],{"fr":65,"es":17,"de":52,"en":7,"it":7})
        self.assertEqual(r["partially_reconciled_singular_source_floors"],9)
        valor=next(x for x in rows if x["word"]=="valor")
        self.assertGreater(valor["F"][0],56.7)
        self.assertEqual(len(valor["partial_lexical_floor_source_loci"]),2)
        self.assertTrue(all(x["F"][0]>0 and x["scope_score_is_not_sense_frequency"] and x["representative"] is None for x in rows))
        self.assertEqual(sum(r["individual_source_attestations"].values()),221)
        self.assertEqual(next(x for x in rows if x["word"]=="vocal" and x["language"]=="es")["language"],"es")

    def test_bounded_index_subtitle_and_sanitas_candidate_audits(self):
        a=json.loads((HERE/"six-language-bounded-index-audit-receipt.json").read_text())
        self.assertEqual(a["languages_verified"],6)
        self.assertEqual(a["samples_verified"],12)
        self.assertFalse(a["stage643_pool_certified"])
        d=json.loads((HERE/"subtitle-raw-surface-audit-receipt.json").read_text())
        self.assertEqual(d["original_source_files"],9)
        self.assertEqual(d["overt_count_checks"],5824172)
        self.assertFalse(d["frequency_source_counts_replaced"])
        t=json.loads((HERE/"fr-sanitas-finite-dictionary-triage-receipt.json").read_text())
        self.assertEqual(t["possible_research_competitors"],["sanitariser","sanité"])
        self.assertEqual(t["archive_scope_leader_in_observed_subset"],"santé")
        self.assertIsNone(t["global_representative"])
        self.assertTrue(t["actual_horizon_incomplete"])

    def test_exact_russian_variants_do_not_and_model_acceptance_stays_open(self):
        d=json.loads((HERE/"exact-russian-lexeme-frequency-receipt.json").read_text())
        raw=gzip.decompress((HERE/"exact-russian-lexeme-frequency-profiles.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),d["output_sha256"])
        a={x["word"]:x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(len(a),4)
        self.assertTrue(all(q["published_lemma"]=="курьез" for q in a["курьёз"]["attested_loci"].values()))
        self.assertTrue(all(x["not_counted_for_one_sense"] for x in a.values()))
        f=json.loads((HERE/"sanitas-original-corpus-title-occurrences-receipt.json").read_text())
        raw=gzip.decompress((HERE/"sanitas-original-corpus-title-occurrences.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),f["output_sha256"])
        t={x["word"]:x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(sum(x[2] for x in t["sanité"]["raw_wac_lemma_spelling_rows"]),11)
        self.assertEqual(t["sanitariser"]["raw_book_lemma_pos_rows"],[])
        self.assertTrue(t["sanitariser"]["raw_wordform_absence_not_assigned_lexical_zero"])
        q=json.loads((HERE/"experimental-model-index-acceptance-audit.json").read_text())
        self.assertEqual(q["old_active_model_scopes"],8224)
        self.assertEqual(q["scope_retention_audit"]["owner_overlays_preserved"],6)
        self.assertEqual(q["scope_retention_audit"]["separate_prior_owner_catalogue_preserved"],88)
        self.assertEqual(q["globally_certified_representatives"],0)
        self.assertFalse(q["independent_scientific_test_used"])

    def test_native_direct_documentary_origins_and_alternatives(self):
        x=json.loads((HERE/"reviewed-localized-direct-native-formations-receipt.json").read_text())
        raw=gzip.decompress((HERE/"reviewed-localized-direct-native-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),x["output_sha256"])
        a={q["word"]:q for q in map(json.loads,raw.splitlines())}
        self.assertEqual(len(a),6)
        self.assertEqual(a["serviette"]["first_component"],"-iette")
        self.assertEqual(a["nutriente"]["first_component"],"-nte")
        self.assertNotEqual(a["puriste"]["stable_model"],a["purisme"]["stable_model"])
        raw=gzip.decompress((HERE/"held-localized-direct-native-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),x["hold_sha256"])
        self.assertEqual({x["word"] for x in map(json.loads,raw.splitlines())},{"tendon","nutritivo"})

    def test_corpes_original_positive_POS_and_spanish_model_competition(self):
        s=json.loads((HERE/"corpes-original-lemma-pos-receipt.json").read_text())
        self.assertEqual(s["approved_exact_spelling_sum_reconciliations"],101435)
        self.assertEqual(s["unreconciled_approved_spellings_count"],24)
        raw=gzip.decompress((HERE/"corpes-original-lemma-pos-scopes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),s["pos_scope_sha256"])
        w={a["archive_id"]:a for a in map(json.loads,raw.splitlines())}
        self.assertEqual(w["8375"]["grammatical_code"],"A")
        self.assertEqual(w["8375"]["positive_lemma_POS_ipm"],"0.266148")
        self.assertEqual(w["700"]["grammatical_code"],"N")
        r=json.loads((HERE/"spanish-competitive-historical-models-receipt.json").read_text())
        self.assertEqual(r["model_scopes"],4)
        q=json.loads((HERE/"model-frequency-frontier-priorities-receipt.json").read_text())
        self.assertGreaterEqual(q["additional_POS_bounded_out_pairs"],1)
        upper=gzip.decompress((HERE/"model-frequency-frontier-priorities.jsonl.gz").read_bytes())
        comparisons={x["model"]:x for x in map(json.loads,upper.splitlines())}
        key="stage643:model:voc:es:latin-pivot:uocalis"
        self.assertIn(["et11:membership:12727","provocador"],comparisons[key]["frontier_candidates_by_reason"]["reconciled_POS_ceiling_strictly_below_verified_frequency_floor"])
        f=gzip.decompress((HERE/"integrated-documented-formation-groups.jsonl.gz").read_bytes())
        a={x["model"]:x for x in map(json.loads,f.splitlines())}
        self.assertEqual(a["stage643:model:aud:es:latin-pivot:auditor"]["possible_lexemes"],
                         ["et11:lexeme:700","et11:lexeme:704"])
        self.assertIsNone(a["stage643:model:aud:es:latin-pivot:auditor"]["representative_lexeme"])

    def test_expanded_spanish_horizon_does_not_promote_outsider(self):
        h=json.loads((HERE/"es-documented-competitive-horizons-receipt.json").read_text())
        raw=gzip.decompress((HERE/"es-documented-competitive-horizons.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),h["output_sha256"])
        self.assertEqual(h["focused_candidate_count"],64)
        self.assertEqual(h["complete_global_model_inventories"],0)
        v=json.loads((HERE/"es-valorar-new-competitor-proof.json").read_text())
        self.assertEqual(v["word"],"valorar")
        self.assertLess(v["lexeme_F"][0],v["archive_incumbent_valor_F"][0])
        self.assertGreater(v["lexeme_F"][1],v["archive_incumbent_valor_F"][0])
        self.assertFalse(v["new_normative_membership_awarded"])
        self.assertFalse(v["observing_complete_indices"])

    def test_full_bnc_tagged_comparison_does_not_replace_approved_data(self):
        r=json.loads((HERE/"bnc-complete-tagged-lexical-diagnostics-receipt.json").read_text())
        raw=gzip.decompress((HERE/"bnc-complete-tagged-lexical-diagnostics.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["original_tagged_record_loci_sha256"])
        self.assertEqual(r["full_BNC_documents"],4049)
        self.assertEqual(r["selected_heads"],45)
        self.assertEqual(sum(x[2] for x in r["numerical_comparisons"]),45)
        self.assertFalse(r["production_changed"])

    def test_BNC_all_forms_and_independent_POS_in_exact_lexical_bridge(self):
        r=json.loads((HERE/"bnc-original-spacy-contributor-replay-receipt.json").read_text())
        raw=gzip.decompress((HERE/"bnc-original-spacy-contributor-replay.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        self.assertEqual(r["scoped_results"]["all_forms_reconcile_to_tagged_and_frozen"],8)
        self.assertEqual(r["experiments"]["lookup_case_sensitive/0/raw"]["reconciled"],65509)
        a={x["word"]:x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(a["animator"]["binned_xml_forms"],[["animator",23],["animators",17]])
        profiles=gzip.decompress((HERE/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes())
        profiles={x["word"]:x for x in map(json.loads,profiles.splitlines()) if x["language"]=="en"}
        self.assertEqual(len(profiles),7)
        self.assertEqual(profiles["animator"]["positive_source_rebased"],{"en/bnc-clean2.lemmatized_spacy_ipm6.json":0.417553})
        self.assertNotIn("credibility",profiles)
        self.assertTrue(all(x["representative"] is None for x in profiles.values()))

    def test_finite_reverse_model_census_still_requires_membership_and_horizon(self):
        a=json.loads((HERE/"all-documented-model-reverse-neighbors-receipt.json").read_text())
        b=gzip.decompress((HERE/"all-documented-model-reverse-neighbors.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        self.assertEqual(a["documented_models_screened"],96)
        self.assertEqual(a["finite_dictionary_editions"],6)
        self.assertEqual(a["candidate_rows"],124)
        self.assertEqual(a["model_pools_closed"],0)
        rows=list(map(json.loads,b.splitlines()))
        self.assertTrue(all(x["representative"] is None and not x["accepted_membership"] for x in rows))
        v=next(x for x in rows if x["word"]=="vocalmente")
        self.assertEqual(v["exact_dictionary_loci"][0][-1][0][2:],[ "vocale","suffix","-mente"])
        self.assertFalse(v["saved_routes"])

    def test_outside_original_approved_frequency_bounds_do_not_confirm_candidates(self):
        r=json.loads((HERE/"outside-model-neighbor-spelling-bounds-receipt.json").read_text())
        b=gzip.decompress((HERE/"outside-model-neighbor-spelling-bounds.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual(r["outside_archival_candidate_rows"],97)
        self.assertEqual(r["frequency_sources_reconciled"],20)
        self.assertEqual(r["strict_noncompetitive_leads"],15)
        self.assertTrue(all(x["bounded_F"][1]<x["model_floor"] for x in map(json.loads,b.splitlines()) if x["cannot_win_this_model_by_bound"]))
        self.assertTrue(all(not x["positive_membership_awarded"] and not x["positive_lexical_frequency_proven"] for x in map(json.loads,b.splitlines())))

    def test_all_working_exact_bases_reopened_without_promoting_documentary_leads(self):
        r=json.loads((HERE/"all-accepted-base-dictionary-routes-receipt.json").read_text())
        b=gzip.decompress((HERE/"all-accepted-base-dictionary-routes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual(r["eligible_base_scopes"],387)
        self.assertEqual(r["distinct_family_ids_with_bound_archive_base"],88)
        rows=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(rows),742)
        self.assertEqual(sum(not x["saved_routes"] for x in rows),98)
        self.assertTrue(all(x["archive_base_scopes"] and not x["accepted_new_membership"] for x in rows))

    def test_itwac_original_morph_it_binds_only_exact_one_head_lexical_counts(self):
        a=json.loads((HERE/"itwac-unique-lemma-scope-replay-receipt.json").read_text())
        b=gzip.decompress((HERE/"itwac-unique-lemma-scope-replay.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        self.assertEqual(a["morphit_048_lines"],505074)
        self.assertEqual(a["unique_lexical_scope_count"],7)
        rows={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(rows["finalità"]["positive_IPM"],"88.795951")
        self.assertIsNone(rows["uditorio"]["positive_IPM"])
        self.assertEqual({x[1] for x in rows["uditorio"]["italian_edition_dictionary_loci"]},{"noun","adj"})
        self.assertTrue(all(x["excluded_single_sense_allocation"] for x in rows.values()))

    def test_reverse_doc_exact_models_keep_two_french_dent_formations_separate(self):
        a=json.loads((HERE/"reviewed-reverse-base-formations-receipt.json").read_text())
        b=gzip.decompress((HERE/"reviewed-reverse-base-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        self.assertEqual(a["documented_exact_archive_models"],10)
        rows={(x["language"],x["word"]):x for x in map(json.loads,b.splitlines())}
        self.assertNotEqual(rows["fr","dentier"]["stable_model"],rows["fr","dentiste"]["stable_model"])
        self.assertEqual(rows["fr","coexister"]["first_component"],"co-")
        self.assertEqual(rows["fr","recourir"]["first_component"],"re-")
        self.assertTrue(all(not x["new_membership"] and x["final_representative"] is None for x in rows.values()))

    def test_bnc_document_cutoff_is_a_corpus_fact_not_a_lemma_zero(self):
        r=json.loads((HERE/"bnc-original-document-distributions-receipt.json").read_text())
        b=gzip.decompress((HERE/"bnc-original-document-coverage.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["archived_wordform_coverage_sha256"])
        self.assertEqual(r["source_document_distributions"],13183627)
        self.assertEqual(r["observed_minimum_document_count"],4)
        self.assertEqual(r["word_rows_both_columns_equal"],109083)
        self.assertEqual(r["above_cutoff_not_in_public_wordlist"],0)
        self.assertFalse(r["exact_document_identity_reconciled"])
        rows={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(rows["audiometric"]["original_observed_wordform_count"],10)
        self.assertEqual(rows["audiometric"]["original_observed_document_count"],2)
        self.assertTrue(all(not x["zero_lexeme_ipm_inferred"] for x in rows.values()))

    def test_finite_frontier_retains_outside_leads_in_all_four_archive_singletons(self):
        a=json.loads((HERE/"cross-source-model-frontier-ranking-receipt.json").read_text())
        b=gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        p={x["model"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(a["models_screened"],len(p))
        self.assertEqual(a["state_counts"],dict(Counter(x["working_ranking_status"] for x in p.values())))
        self.assertGreaterEqual(a["state_counts"]["archive_unique_external_competitor_open"],3)
        self.assertGreaterEqual(a["state_counts"]["archive_unique_finite_outside_clear_global_inventory_open"],11)
        def cand(k):
            return {x["key"] for x in p[k]["observed_outside_candidates"] if x["can_overtake_current_floor"]}
        for l,w in (("es","audicionar"),("it","radioaudizione")):
            k=f"stage643:model:aud:{l}:latin-pivot:auditio"
            self.assertNotIn(w,cand(k))
            q=next(x for x in p[k]["observed_outside_candidates"] if x["key"]==w)
            self.assertLess(q["exact_source_consolidated_F"][1],p[k]["verified_floor"])
        fr_key="stage643:model:san:fr:latin-pivot:sanitas"
        self.assertEqual(cand(fr_key),set())
        self.assertEqual({x["key"] for x in p[fr_key]["observed_outside_candidates"] if x["exact_source_consolidated_F"]}, 
                         {"sanité","sanitariser","sanitarisation","sanitariste"})
        self.assertIn("sanité",{x["key"] for x in p[fr_key]["observed_outside_candidates"]})
        val="stage643:model:val:es:latin-pivot:ualor"
        self.assertEqual(cand(val),set())
        self.assertEqual([x["key"] for x in p[val]["observed_outside_candidates"]],["valorar"])
        self.assertGreater(p[val]["verified_floor"],p[val]["observed_outside_candidates"][0]["highest_observed_ceiling"])
        self.assertTrue(all(not x["global_candidate_inventory_closed"] and x["final_representative"] is None for x in p.values()))

    def test_spanish_mixed_source_mass_is_recovered_without_wordform_to_sense_transfer(self):
        r=json.loads((HERE/"stanza-spanish-wordform-mass-receipt.json").read_text())
        self.assertEqual(r["raw_wordforms"],2976458)
        self.assertEqual(r["pre_lemmatization_rows"],101981)
        self.assertEqual(r["approved_lemma_rows"],64322)
        self.assertEqual(r["shared_exact_integer_denominator"],972972054)
        self.assertEqual(r["audicionar_truncation_diagnostic"]["original_exact_lowercase_form_count"],36)
        v=r["profiled_words"]["valor"]
        self.assertEqual(v["lowercase_noun_surface_floor_research_only"],115266)
        self.assertEqual(v["approved_lemma_rows"][1],261383)
        self.assertFalse(v["sense_IPM_assigned"])
        self.assertFalse(r["positive_lexical_frequency_integrated"])

    def test_radioaudizione_original_sources_do_not_import_a_subtitle_zero(self):
        r=json.loads((HERE/"it-radioaudizione-source-receipt.json").read_text())
        self.assertEqual(r["itwac_original_labels_by_form"]["radioaudizione"],[[100201,"radioaudizione",149]])
        self.assertEqual(r["itwac_original_labels_by_form"]["radioaudizioni"],[[2852287,"RADIOAUDIZIONI",1]])
        self.assertEqual(r["reconciled_approved_itwac_spelling_ipm"],"0.095559")
        self.assertGreater(r["source_conservative_F"][1],50)
        self.assertLess(r["hypothesis_F_if_both_subtitle_exports_establish_approved_scope_zero"][1],1)
        self.assertTrue(r["no_approved_lexeme_frequency_or_manual_zero_asserted"])
        self.assertFalse(r["new_membership"])

    def test_stanza_whole_input_replay_holds_changed_lemmas_and_binds_four_singular_floors(self):
        r=json.loads((HERE/"stanza-es-contributors-full-receipt.json").read_text())
        b=gzip.decompress((HERE/"stanza-es-contributors-full.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["wordform_map_sha256"])
        self.assertEqual(r["wordform_rows_processed"],101981)
        self.assertEqual(r["approved_spelling_lemma_rows_replayed_exactly"],60553)
        self.assertNotEqual(r["reviewed_heads"]["auditorio"]["focused_or_full_replay_ipm"],float(r["reviewed_heads"]["auditorio"]["approved_ipm"]))
        a=json.loads((HERE/"stanza-es-verified-singular-lexical-bounds-receipt.json").read_text())
        r=gzip.decompress((HERE/"stanza-es-verified-singular-lexical-bounds.jsonl.gz").read_bytes())
        self.assertEqual(sha256(r).hexdigest(),a["output_sha256"])
        self.assertEqual(a["scopes"],4)
        scopes={x["word"]:x for x in map(json.loads,r.splitlines())}
        self.assertEqual(scopes["valor"]["actual_lexical_source_IPM"],[118.467945,268.643893])
        self.assertTrue(all(not x["entire_lemma_allocated_to_single_sense"] for x in scopes.values()))

    def test_French_named_candidate_raw_bound_remains_conditional(self):
        a=json.loads((HERE/"fr-sanitas-raw-upper-sensitivity-receipt.json").read_text())
        r=gzip.decompress((HERE/"fr-sanitas-raw-upper-sensitivity.jsonl.gz").read_bytes())
        self.assertEqual(sha256(r).hexdigest(),a["output_sha256"])
        self.assertEqual(a["conditionally_strict"],1)
        q={x["word"]:x for x in map(json.loads,r.splitlines())}
        self.assertLess(q["sanité"]["original_spelling_conditioned_hypothetical_F"][1],q["sanité"]["initial_archive_incumbent_lower"])
        self.assertTrue(all(not x["firm_candidate_exclusion"] and not x["actual_zero_imputed"] for x in q.values()))

    def test_historical_hermit_and_June_stanza_source_reproduction(self):
        h=json.loads((HERE/"hermit-lookup-final-filter-provenance-receipt.json").read_text())
        p=gzip.decompress((HERE/"hermit-lookup-final-filter-provenance.jsonl.gz").read_bytes())
        self.assertEqual(sha256(p).hexdigest(),h["output_sha256"])
        self.assertEqual(h["exact_intermediate_sources"],5)
        self.assertTrue(all(x["byte_identical_uncleaned"] for x in map(json.loads,p.splitlines())))
        s=json.loads((HERE/"stanza-es-contributors-full-june2026-all-receipt.json").read_text())
        self.assertTrue(s["byte_identical_to_locked_approved_file"])
        self.assertEqual(s["approved_spelling_lemma_rows_replayed_exactly"],64322)
        self.assertEqual(s["all_wordform_contributor_rows"],101981)
        r=gzip.decompress((HERE/"stanza-es-contributors-full-june2026-all.jsonl.gz").read_bytes())
        self.assertEqual(sha256(r).hexdigest(),s["wordform_map_sha256"])

    def test_exact_Stanza_expands_nine_lower_bounds_but_holds_homographs(self):
        a=json.loads((HERE/"stanza-es-byte-exact-lexical-floors-receipt.json").read_text())
        b=gzip.decompress((HERE/"stanza-es-byte-exact-lexical-floors.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        self.assertEqual(a["scopes"],9)
        self.assertIn("auditorio",a["separately_held_ambiguities"])
        self.assertTrue(all(not x["entire_lemma_allocated_to_single_sense"] for x in map(json.loads,b.splitlines())))

    def test_French_original_lexical_envelopes_include_observed_participle(self):
        a=json.loads((HERE/"verified-french-sanitas-outside-bounds-receipt.json").read_text())
        b=gzip.decompress((HERE/"verified-french-sanitas-outside-bounds.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),a["output_sha256"])
        self.assertEqual(a["strictly_below_archive_incumbent"],2)
        q={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertTrue(all(x["kept_unverified_book_frequency_null"] and not x["complete_model_inventory"] for x in q.values()))
        self.assertIn([2823499,"sanitarisée",1],q["sanitariser"]["original_native_lemma_upper_envelope"])
        self.assertIn("sanitarisation",a["other_original_wordforms_needing_independent_history"])

    def test_form_gate_retains_98_candidates_without_treating_clitics_as_derivations(self):
        h=json.loads((HERE/"new-base-routes-after-terminal-form-screen-receipt.json").read_text())
        b=gzip.decompress((HERE/"new-base-routes-after-terminal-form-screen.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        self.assertEqual(h["all_candidates_recovered"],98)
        self.assertEqual(h["considered_status_counts_after_form_gate"]["positive_approved_spelling_on_explicit_derivational_edge"],19)
        self.assertEqual(h["considered_status_counts_after_form_gate"]["proven_terminal_clitic_of_archive_base_not_lexical_derivative"],11)
        words={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertTrue(words["darmi"]["proven_form_only"] and words["darmi"]["original_approved_counts_preserved"])
        self.assertFalse(words["strictement"]["proven_form_only"])

    def test_pronominal_form_uses_earlier_prefix_without_removing_membership(self):
        h=json.loads((HERE/"reviewed-italian-pronominal-models-receipt.json").read_text())
        b=gzip.decompress((HERE/"reviewed-italian-pronominal-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        a=list(map(json.loads,b.splitlines()))
        self.assertEqual({r["word"] for r in a},{"astenersi","astensione"})
        self.assertEqual({r["first_component"] for r in a},{"abs-"})
        self.assertTrue(all(not r["removed_member"] for r in a))
        self.assertEqual(h["unbound_homograph_preserved"]["word"],"referenziale")

    def test_two_new_outside_adverbs_get_proof_not_production_memberships(self):
        h=json.loads((HERE/"bound-outside-adverbs-working-hypotheses-receipt.json").read_text())
        b=gzip.decompress((HERE/"bound-outside-adverbs-working-hypotheses.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        self.assertEqual(h["independently_recomputed"],2)
        rows={a["word"]:a for a in map(json.loads,b.splitlines())}
        self.assertGreater(rows["strictement"]["lexeme_F"][0],24)
        self.assertGreater(rows["strettamente"]["lexeme_F"][0],31)
        self.assertTrue(all(a["working_admissibility_supported"] and not a["normative_membership_added"] and a["final_representative"] is None for a in rows.values()))

    def test_two_novel_French_challengers_bounded_without_deciding_etymology(self):
        h=json.loads((HERE/"verified-french-sanitas-novel-outside-bounds-receipt.json").read_text())
        b=gzip.decompress((HERE/"verified-french-sanitas-novel-outside-bounds.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        self.assertEqual(h["original_subtitle_rows"],834768)
        self.assertEqual(h["original_native_web_rows"],5182078)
        rows={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(rows),{"sanitarisation","sanitariste"})
        self.assertTrue(all(r["F"][1]<r["incumbent_floor"] and r["donor_unverified"] and not r["complete_model_inventory"] for r in rows.values()))

    def test_public_opus_prefix_pilot_does_not_assert_full_corpus_identity(self):
        p=json.loads((HERE/"opus2016-es-title-prefix-replay-receipt.json").read_text())
        self.assertEqual(p["selected_film_title_directories"],1173)
        self.assertEqual(p["total_original_available_first_titles"],76142)
        self.assertEqual(p["case_preserved_valor_counts"]["canonical_lowercase"],309)
        self.assertFalse(p["complete_archive"])
        self.assertFalse(p["trusted_lexical_IPM_assigned"])

    def test_same_lexeme_bounds_intersect_without_imposing_one_sense(self):
        rows=[self.row("a1","a",[10,40]),self.row("a2","a",[25,30]),self.row("b","b",[15,24])]
        r=select("root:test",rows,True)
        self.assertEqual(r["representative_lexeme"],"a")
        self.assertIsNone(r["representative_scope"])
        self.assertEqual(r["archived_scopes_retained"],["a1","a2","b"])

    def test_same_lexeme_incompatible_bounds_fail_closed_without_dropping_archive_rows(self):
        rows=[self.row("a1","a",[10,20]),self.row("a2","a",[21,30]),self.row("b","b",[15,22])]
        r=select("root:test",rows,True)
        self.assertIsNone(r["representative_lexeme"])
        self.assertEqual(r["reason"],"incompatible_same_lexeme_frequency_intervals")
        self.assertEqual(r["incompatible_lexeme_intervals"],["a"])
        self.assertEqual(r["archived_scopes_retained"],["a1","a2","b"])

    def test_original_title_deduplicated_replay_does_not_impute_a_near_match(self):
        r=json.loads((HERE/"opus2016-es-title-exact-replay-receipt.json").read_text())
        self.assertTrue(r["complete_archive"])
        self.assertEqual(r["selected_film_title_directories"],76142)
        self.assertEqual(r["approved_raw_wordform_control_counts"]["valor"],[22884,22915])
        self.assertEqual(r["candidate_noun_context_counts"]["el"],6033)
        self.assertFalse(r["trusted_lexical_IPM_assigned"])
        x=json.loads((HERE/"valor-original-subtitle-noun-floor-receipt.json").read_text())
        self.assertEqual(x["minimum_confirming_noun_contexts_needed_for_strict_F_order"],1296)
        self.assertFalse(x["actual_comparative_frequency_change_allowed"])

    def test_original_2018_release_bounds_only_adjacent_common_noun_not_its_senses(self):
        p=HERE/"valor-original-subtitle-noun-floor-2018-receipt.json"
        r=json.loads(p.read_text())
        source=(HERE/r["source_release_receipt"]).read_bytes()
        self.assertEqual(sha256(source).hexdigest(),r["source_release_receipt_sha256"])
        s=json.loads(source)
        self.assertEqual(s["selected_film_title_directories"],91738)
        self.assertEqual(s["approved_raw_wordform_control_counts"]["valor"],[27034,27034])
        self.assertEqual(len(s["approved_raw_wordform_control_counts"]),13)
        self.assertTrue(all(lo==hi for lo,hi in s["approved_raw_wordform_control_counts"].values()))
        self.assertTrue(s["strict_contexts_no_intervening_xml_tags_or_bytes"])
        self.assertLessEqual(s["candidate_noun_context_counts"]["el"],7172)
        self.assertGreater(s["candidate_noun_context_counts"]["el"],r["minimum_confirming_noun_contexts_needed_for_strict_F_order"])
        self.assertAlmostEqual(r["actual_lexical_source_IPM"][0],
          1e6*s["candidate_noun_context_counts"]["el"]/r["historical_denominator"])
        ds=list(map(json.loads,gzip.decompress((HERE/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes()).splitlines()))
        z,=[q for q in ds if q["scope"]=="et11:membership:12386"]
        self.assertEqual((z["lexeme"],z["sense"]),(r["lexeme"],r["sense"]))
        self.assertEqual([q["ipm"] for q in z["ipm_by_source"] if q["source"]==r["source"]],[r["actual_lexical_source_IPM"]])
        self.assertTrue(z["scope_score_is_not_sense_frequency"])
        self.assertFalse(r["full_model_pool_closed"])

    def test_german_ag_pivots_do_not_group_action_agent_and_prefix_derivatives(self):
        r=json.loads((HERE/"german-ag-historical-branches-receipt.json").read_text())
        b=gzip.decompress((HERE/"german-ag-historical-branches.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        z={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(len(z),7)
        self.assertEqual(r["separate_proven_topologies"],6)
        self.assertEqual(z["Agent"]["stable_model"],z["Agentur"]["stable_model"])
        self.assertNotEqual(z["Agent"]["stable_model"],z["Akteur"]["stable_model"])
        self.assertNotEqual(z["Reaktion"]["stable_model"],z["Aktion"]["stable_model"])
        self.assertTrue(all(not q["normative_membership_added"] and not q["model_pool_closed"] for q in z.values()))

    def test_early_german_prefixes_use_donor_morphemes_not_recent_suffixes(self):
        r=json.loads((HERE/"german-historical-prefix-lanes-receipt.json").read_text())
        raw=gzip.decompress((HERE/"german-historical-prefix-lanes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        m={q["word"]:q for q in map(json.loads,raw.splitlines())}
        self.assertEqual(len(m),11)
        self.assertEqual(r["canonical_first_model_keys"],10)
        self.assertEqual(m["absolut"]["stable_model"],m["Absolution"]["stable_model"])
        self.assertEqual(m["Attraktion"]["first_component"],"ad-")
        self.assertEqual(m["Attraktion"]["documented_prefix_allomorph"],"at-")
        self.assertTrue(all(not q["new_normative_membership"] and not q["model_pool_closed"] for q in m.values()))
        bound={q["word"]:q for q in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        self.assertIsNone(bound["Attraktion"]["frequency_F"])

    def test_documentary_nutritivo_resolves_native_formation_not_one_sense_frequency(self):
        r=json.loads((HERE/"spanish-nutritivo-documentary-lane-receipt.json").read_text())
        raw=gzip.decompress((HERE/"spanish-nutritivo-documentary-lane.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        q=json.loads(raw)
        self.assertEqual((q["word"],q["raw_scope_base"],q["first_component"]),("nutritivo","et11:membership:8377","-ivo"))
        z,=[r for r in map(json.loads,gzip.decompress((HERE/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz").read_bytes()).splitlines()) if r["word"]=="nutritivo"]
        self.assertEqual(z["positive_source_rebased"]["es/corpes_xxi.lemma.cleaned_ipm6.json"],7.153404)
        self.assertTrue(z["scope_score_is_not_sense_frequency"])
        self.assertTrue(r["unbound_tendon_case_untouched"])

    def test_pfeifer_article_horizon_plus_classical_prefix_chains(self):
        k=json.loads((HERE/"pfeifer-exact-head-priority-articles-receipt.json").read_text())
        b=gzip.decompress((HERE/"pfeifer-exact-head-priority-articles.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),k["output_sha256"])
        self.assertEqual(k["german_scope_inventory"]["unbound_exact_article_scopes"],447)
        self.assertEqual(k["german_scope_inventory"]["unbound_distinct_head_routes"],431)
        self.assertEqual(k["states"],{"article_names_exact_head":60})
        self.assertFalse(k["article_prose_redistributed"])
        a=json.loads((HERE/"german-pfeifer-priority-prefix-proofs-receipt.json").read_text())
        raw=gzip.decompress((HERE/"german-pfeifer-priority-prefix-proofs.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),a["output_sha256"])
        q={x["word"]:x for x in map(json.loads,raw.splitlines())}
        self.assertEqual(len(q),7)
        self.assertEqual(q["attraktiv"]["stable_model"],"stage643:model:trah:de:prefix:direction:ad")
        self.assertEqual(q["konkret"]["first_component"],"con-")
        self.assertTrue(all(not r["model_pool_closed"] and not r["lexical_frequency_from_history"] for r in q.values()))

    def test_pfeifer_suffix_continuity_precedes_the_last_german_ending(self):
        h=json.loads((HERE/"german-pfeifer-priority-suffix-proofs-receipt.json").read_text())
        b=gzip.decompress((HERE/"german-pfeifer-priority-suffix-proofs.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        q={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual((len(q),h["independent_model_keys"]),(10,9))
        self.assertEqual(q["schriftlich"]["first_component"],"-t")
        self.assertEqual(q["alternativ"]["stable_model"],q["Alternative"]["stable_model"])
        self.assertEqual(q["national"]["first_component"],"-tio")
        self.assertTrue(all(not r["normative_membership_changed"] and not r["model_pool_closed"] for r in q.values()))

    def test_documented_component_never_silently_skips_model_join(self):
        r=json.loads((HERE/"reconciled-documentary-model-keys-receipt.json").read_text())
        b=gzip.decompress((HERE/"reconciled-documentary-model-keys.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual((r["baseline_documentary_component_only_scopes"],r["reconciled_model_scope_keys"]),(9,8))
        rows={x["scope"]:x for x in map(json.loads,gzip.decompress((HERE/"integrated-reviewed-bindings.jsonl.gz").read_bytes()).splitlines())}
        for q in map(json.loads,b.splitlines()):
            self.assertEqual(rows[q["archive_id"]]["documented_model"],q["stable_model"])
            self.assertEqual(rows[q["archive_id"]]["authority"],q["prior_authority_preserved"])
            self.assertFalse(q["source_frequency_changed"])
        held=rows["et11:membership:10603"]
        self.assertIsNone(held["documented_model"])
        self.assertIn("documented_component_without_canonical_model_key",held["blockers"])
        self.assertIn("no_confirmed_exact_membership",held["blockers"])

    def test_tlfi_current_pos_and_classical_first_formation_are_separate_inputs(self):
        pre=json.loads((HERE/"fr-tlfi-priority-documentary-routes-receipt.json").read_text())
        b=gzip.decompress((HERE/"fr-tlfi-priority-documentary-routes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),pre["output_sha256"])
        self.assertEqual(pre["attempted_priority_routes"],60)
        self.assertEqual(pre["retrieval_outcomes"]["exact_head_and_POS_one_history"],57)
        rec=json.loads((HERE/"fr-tlfi-priority-classical-chains-receipt.json").read_text())
        b=gzip.decompress((HERE/"fr-tlfi-priority-classical-chains.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        rows={q["word"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual((len(rows),rec["distinct_current_models"]),(10,9))
        self.assertEqual(rows["construire"]["stable_model"],rows["construction"]["stable_model"])
        self.assertEqual(rows["fait"]["TLFi_exact_pos"],"nom")
        self.assertTrue(all(q["lexical_frequency_not_inferred_from_history"] and not q["model_pool_closed"] for q in rows.values()))

    def test_complete_pfeifer_locator_sweep_does_not_claim_automatic_models(self):
        r=json.loads((HERE/"pfeifer-exact-head-priority-articles.expanded-receipt.json").read_text())
        b=gzip.decompress((HERE/"pfeifer-exact-head-priority-articles.expanded.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual(r["fetched_priority_distinct_heads"],424)
        self.assertEqual(r["states"],{"article_names_exact_head":421,"general_page_or_unrelated_head_only":3})
        self.assertEqual(r["new_model_assignments"],0)
        self.assertFalse(r["article_prose_redistributed"])

    def test_exact_pfeifer_head_sections_and_serial_roots_resist_spelling_shortcuts(self):
        r=json.loads((HERE/"pfeifer-expanded-exact-editorial-paragraph-leads-receipt.json").read_text())
        raw=gzip.decompress((HERE/"pfeifer-expanded-exact-editorial-paragraph-leads.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        self.assertEqual(r["subject_rows"],420)
        self.assertEqual(r["result_status"]["strict_classical_parent_visible"],65)
        self.assertFalse(r["publication_text_redistributed"])
        p=json.loads((HERE/"pfeifer-section-attested-serial-models-receipt.json").read_text())
        raw=gzip.decompress((HERE/"pfeifer-section-attested-serial-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),p["output_sha256"])
        m={q["word"]:q for q in map(json.loads,raw.splitlines())}
        self.assertEqual(len(m),36)
        self.assertEqual(m["Segment"]["first_component"],"-men")
        self.assertEqual(m["Perfektion"]["stable_model"],"stage643:model:fac:de:prefix:completion:per")
        self.assertNotEqual(m["formal"]["stable_model"],m["konform"]["stable_model"])
        self.assertTrue(all(not r["normative_membership_changed"] and not r["model_pool_closed"] for r in m.values()))

    def test_russian_vasmer_documentary_and_frequency_grounds_stay_distinct(self):
        h=json.loads((HERE/"russian-vasmer-exact-head-formation-routes-receipt.json").read_text())
        self.assertEqual(h["size_all_original_articles"],18279)
        self.assertEqual(h["current_scope_census"]["modern_exact_head_found"],128)
        self.assertEqual(h["new_model_assignments"],0)
        r=json.loads((HERE/"russian-vasmer-classical-formation-chains-receipt.json").read_text())
        raw=gzip.decompress((HERE/"russian-vasmer-classical-formation-chains.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        z={q["word"]:q for q in map(json.loads,raw.splitlines())}
        self.assertEqual(len(z),45)
        self.assertEqual(z["национальный"]["stable_model"],z["нация"]["stable_model"])
        self.assertEqual(z["информация"]["first_component"],"in-")
        self.assertTrue(all(not r["new_normative_membership"] for r in z.values()))
        f=json.loads((HERE/"russian-vasmer-classical-frequency-receipt.json").read_text())
        self.assertEqual(sum(f["positive_typed_original_source_lanes"].values()),80)
        self.assertEqual({r[0] for r in f["unbound_POS_or_source_rows"]},{"инвенция","процесс","рекреация","формальный","проект","национальный","натуральный","ординарный","пропозиция"})

    def test_documented_russian_outsiders_bounded_without_promoting_surface_leads(self):
        r=json.loads((HERE/"russian-two-outside-model-frontiers-receipt.json").read_text())
        data=gzip.decompress((HERE/"russian-two-outside-model-frontiers.jsonl.gz").read_bytes())
        self.assertEqual(sha256(data).hexdigest(),r["output_sha256"])
        self.assertEqual(r["pinned_Russian_dictionary_lines"],443260)
        self.assertEqual(r["missing_source_counts_filled_with_zero"],0)
        raw=gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes())
        z=[q for q in map(json.loads,raw.splitlines()) if q["model"] in {"stage643:model:form:ru:prefix:direction:in","stage643:model:mod:ru:latin-pivot:modulus"}]
        self.assertEqual({q["model"] for q in z},{"stage643:model:form:ru:prefix:direction:in","stage643:model:mod:ru:latin-pivot:modulus"})
        self.assertTrue(all(not q["untriaged_potentially_competitive_outside_spellings"] and not q["global_candidate_inventory_closed"] for q in z))
        candidates={b["key"]:b for q in z for b in q["observed_outside_candidates"]}
        self.assertEqual(set(candidates),{"информационный","информативный","дезинформация","авиамодель","модуль"})
        self.assertTrue(all(not q["can_overtake_current_floor"] for q in candidates.values()))

    def test_russian_subtitle_original_rounding_and_lexical_floor_scopes(self):
        r=json.loads((HERE/"russian-subtitle-full-pymorphy-source-replay-receipt.json").read_text())
        self.assertEqual(r["approved_lexical_profiles"],496976)
        self.assertEqual(r["exact_approved_lemma_per_form_IPM_matches"],496964)
        self.assertEqual(r["exact_approved_lemma_IPM_matches"],426851)
        self.assertEqual(len(r["exact_rounding_residual_rows"]),12)
        self.assertFalse(r["exact_source_lock_proof_complete"])
        s=json.loads((HERE/"russian-subtitle-exact-scoped-frequency-floors-receipt.json").read_text())
        b=gzip.decompress((HERE/"russian-subtitle-exact-scoped-frequency-floors.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),s["output_sha256"])
        a={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertAlmostEqual(a["информация"]["F"][0],81.79465458224814)
        self.assertAlmostEqual(a["модель"]["F"][0],74.00543962811265)
        self.assertEqual(a["модель"]["selected_unambiguous_instrumental_singular"]["count"],866)
        self.assertTrue(all(not r["source_profile_edited"] and not r["frequency_applies_to_single_sense"] for r in a.values()))
        tri=json.loads((HERE/"russian-outside-surface-morphology-triage-receipt.json").read_text())
        self.assertEqual(tri["competitive_unknown_surface_spellings"],78)
        self.assertFalse(tri["global_lexeme_exclusion_applied"])

    def test_Italian_Treccani_formations_hold_homographic_frequency_rows(self):
        r=json.loads((HERE/"it-treccani-exact-priority-articles-receipt.json").read_text())
        self.assertEqual(r["priority_heads_attempted"],65)
        self.assertEqual(r["outcomes"]["exact_current_publisher_article"],50)
        f=json.loads((HERE/"it-treccani-priority-early-formations-receipt.json").read_text())
        b=gzip.decompress((HERE/"it-treccani-priority-early-formations.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),f["output_sha256"])
        self.assertEqual(f["exact_archival_Italian_formations"],14)
        q={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual({q[w]["first_component"] for w in ("ritenere","ottenere","contenere","sostenere")},{"re-","ob-","con-","sub-"})
        self.assertTrue(all(r["no_normative_eligibility_change"] and not r["model_pool_closed"] for r in q.values()))
        c=json.loads((HERE/"it-treccani-priority-typed-frequencies-receipt.json").read_text())
        self.assertEqual(c["pos_breakdown"],{"verb":8,"noun":2})
        self.assertEqual({r[0] for r in c["preserved_nonallocated_word_scopes"]},{"struttura","processo","modello","nazionale"})

    def test_French_expanded_historical_roles_separate_similar_suffixes(self):
        r=json.loads((HERE/"fr-tlfi-audited-exact-formation-cues.expanded-receipt.json").read_text())
        self.assertEqual(r["full_current_head_cue_scan"],175)
        self.assertEqual(r["measured_article_cues"]["scoped_articles_with_independent_review_cues"],36)
        h=json.loads((HERE/"fr-tlfi-expanded-early-models-receipt.json").read_text())
        b=gzip.decompress((HERE/"fr-tlfi-expanded-early-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),h["output_sha256"])
        q={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(len(q),19)
        self.assertEqual(q["vérité"]["stable_model"],q["véritable"]["stable_model"])
        self.assertEqual(len({q[w]["stable_model"] for w in ("position","proposition","disposition","opposition","exposition")}),5)
        self.assertTrue(all(not a["complete_model_inventory"] and not a["exact_lexical_frequency_granted_by_model"] for a in q.values()))

    def test_only_unique_Italian_plural_subtitle_preimage_confers_noun_counts(self):
        r=json.loads((HERE/"italian-subtitle-exact-plural-noun-frequency-receipt.json").read_text())
        b=gzip.decompress((HERE/"italian-subtitle-exact-plural-noun-frequency.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        q=json.loads(b)
        self.assertEqual((q["word"],r["subtitles_selected_point_lanes"]),("struttura",2))
        self.assertEqual({v["raw_original_loci"][0][-1] for v in q["typed_subtitle_lexical_loci"].values()},{891,1149})
        self.assertEqual(set(r["unresolved_homographs"]),{"processo","modello","nazionale"})
        self.assertFalse(q["individual_sense_frequency_assigned"])

    def test_it_contexts_transfer_only_through_identical_source_and_lookup_preimage(self):
        r=json.loads((HERE/"opus2018-it-exact-case-context-receipt.json").read_text())
        self.assertEqual(r["full_crc_verified_unique_films"],55829)
        self.assertEqual(len(r["independent_spelling_controls"]),18)
        self.assertTrue(r["matched_all_candidate_controls"])
        self.assertEqual(r["case_preserving_strict_adjacent_loci"],{"modelli":668,"nazionale":740,"nazionali":28,"processi":479})
        rec=json.loads((HERE/"italian-2018-validated-context-frequency-lanes-receipt.json").read_text())
        raw=gzip.decompress((HERE/"italian-2018-validated-context-frequency-lanes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),rec["output_sha256"])
        z={q["word"]:q for q in map(json.loads,raw.splitlines())}
        self.assertEqual(set(z),{"modello","nazionale","processo"})
        self.assertEqual(z["processo"]["source_scoped_forms"],{"processi":479})
        self.assertTrue(all(r["no_sense_frequency_claim"] and r["F"][0]<r["F"][1] for r in z.values()))

    def test_complete_French_public_locus_census_keeps_competing_historical_routes(self):
        h=json.loads((HERE/"fr-tlfi-priority-documentary-routes.full-receipt.json").read_text())
        self.assertEqual(h["attempted_priority_routes"],997)
        self.assertEqual(h["retrieval_outcomes"]["exact_head_and_POS_one_history"],920)
        r=json.loads((HERE/"fr-tlfi-declared-base-suffix-models-receipt.json").read_text())
        raw=gzip.decompress((HERE/"fr-tlfi-declared-base-suffix-models.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        self.assertEqual({z["word"] for z in map(json.loads,raw.splitlines())},{"portage","ferreux","ferrite"})
        self.assertEqual(set(r["alternative_records_held"]),{"format","tendon"})

    def test_approved_morphological_search_does_not_merge_gloss_or_analogy(self):
        r=json.loads((HERE/"auditio-approved-morphology-horizon-receipt.json").read_text())
        b=gzip.decompress((HERE/"auditio-approved-morphology-horizon.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual(r["new_wordforms_not_previously_seen"],2)
        q={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(set(q),{"auditivamente","radioauditore"})
        self.assertEqual({x["research_assessment"] for x in q.values()},{"different_first_model_not_current_action_branch"})
        self.assertTrue(all(not x["new_membership_approved"] for x in q.values()))

    def test_single_file_title_scope_is_order_invariant_not_release_verified(self):
        n=json.loads((HERE/"valor-single-title-original-scope-guard-receipt.json").read_text())
        self.assertEqual(n["order_invariant_sample_documents"],18988)
        self.assertEqual(n["order_invariant_el_valor_contexts"],1454)
        self.assertEqual(n["order_invariant_conditional_margin"],158)
        self.assertFalse(n["official_release_source_provenances"]["2016"]["mirror_packaging_predates_generation"])
        self.assertTrue(n["official_release_source_provenances"]["2018"]["mirror_packaging_predates_generation"])
        self.assertFalse(n["used_to_change_approved_frequency"])

    def test_exact_spanish_corpus_bounds_preserve_models_and_exclude_polysemy(self):
        name="spanish-single-lexical-head-original-corpus-bounds"
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(name+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(data),2)
        self.assertTrue(all(q["final_representative"] is None for q in data))
        v=json.loads((HERE/"stage643-es-single-head-frequency-parity.json").read_text())
        self.assertEqual(v["new_exact_lexical_intervals"],2)
        self.assertEqual(v["groups_advanced_to_external_competitor_coverage"],2)
        self.assertEqual(v["specific_senses_assigned_frequency"],0)
        self.assertEqual(v["before"]["scopes_with_documented_first_component"],v["after"]["scopes_with_documented_first_component"])
        self.assertEqual(v["before"]["bound_research_model_groups"],v["after"]["bound_research_model_groups"])

    def test_old_italian_registry_extension_distinguishes_native_compounds(self):
        name="italian-registry-extension-treccani-working-bridges"
        rows=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(name+"-receipt.json")).read_text())
        self.assertEqual(sha256(rows).hexdigest(),rec["output_sha256"])
        data={r["word"]:r for r in map(json.loads,rows.splitlines())}
        self.assertEqual(set(data),{"pangrattato","pancarrè"})
        self.assertEqual(data["pancarrè"]["first_component"],"carré:lexical_compound")
        self.assertEqual(data["pangrattato"]["first_component"],"grattato:lexical_compound")
        self.assertNotEqual(data["pancarrè"]["stable_model"],data["pangrattato"]["stable_model"])
        self.assertTrue(all(r["membership_unchanged"] and not r["frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-italian-registry-extension-working-transition.json").read_text())
        self.assertEqual(t["archive_development_groups_relinked"],2)
        self.assertEqual(t["normative_memberships_created"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_development_donor_batch_reuses_history_not_the_recipient_decision(self):
        from compile_registry_extension_donor_batches import donor_templates
        raw={"etymology_templates":[
            {"name":"ety","args":{"1":"es","2":":lbor","3":"la:carnivorus","tree":"1"}},
            {"name":"surf","args":{"1":"es","2":"la","3":"vorare"}},
            {"name":"ety","args":{"1":"es","2":":lbor","3":"la:caro","tree":"2"}},
            {"name":"lbor","args":{"1":"es","2":"la","3":"caro | guess"}},
            {"name":"inh","args":{"1":"it","2":"la","3":"caro"}},
        ]}
        self.assertEqual(list(donor_templates(raw,"es")),[("la","carnivorus")])
        n="stage643-registry-extension-donor-batches"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertTrue(all(r["recipient_senses_still_require_independent_review"] for r in data))
        self.assertGreater(rec["multi_language_clusters"],0)
        self.assertEqual(rec["formation_or_frequencies_granted"],0)

    def test_carnivorus_reuses_one_classical_source_but_separates_recipient_pos(self):
        n="registry-extension-carnivorus-exact-recipient-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        self.assertEqual(rec["shared_historical_checks_performed"],1)
        self.assertTrue(rec["held_spanish_polysemy_requires_more_precise_binding"])
        rows=list(map(json.loads,b.splitlines()))
        self.assertEqual({(r["language"],r["exact_archive_POS"]) for r in rows},{("en","noun"),("fr","adj"),("it","adj")})
        self.assertEqual({r["shared_classical_reference"][1] for r in rows},{"n6841"})
        self.assertTrue(all(not r["frequency_transferred"] for r in rows))
        t=json.loads((HERE/"stage643-carnivorus-registry-extension-working-transition.json").read_text())
        self.assertEqual(t["archive_development_groups_relinked"],3)
        self.assertEqual(t["normative_memberships_created"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_cold_concurrent_adjacency_consumers_build_once(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from tempfile import TemporaryDirectory
        from time import sleep
        from transitive_adjacency_cache import collect
        try:
            import fcntl
        except ImportError:
            self.skipTest("POSIX locking")
        with TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source.gz"
            source.write_bytes(b"fixture")
            called=[]
            gate=Barrier(2)
            result=({("la","x"):[(("en","y"),"y","noun",1,"a"*64,(0,),("la","x"),0,"bor","")]},
                    {"original_lines":1,"explicit_edges":1,"distinct_explicit_ancestor_forms":1})
            def extract(*args):
                called.append(args[0])
                sleep(.04)
                return result
            def cold():
                gate.wait(timeout=5)
                return collect("en",source,sha256(b"fixture").hexdigest(),1,root/"cache",extract,"test_revision")
            with ThreadPoolExecutor(2) as pool:
                tasks=[pool.submit(cold) for _ in range(2)]
                self.assertEqual([x.result(timeout=5) for x in tasks],[result,result])
            self.assertEqual(called,["en"])

    def test_panarium_batch_preserves_proper_basket_senses_only(self):
        n="registry-extension-panarium-exact-recipient-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"panier","pannier"})
        self.assertEqual({q["exact_archive_POS"] for q in data.values()},{"noun"})
        self.assertTrue(all(r["reference"][1][2]==0 and r["shared_classical_reference"][1]=="n33588" and not r["frequency_transferred"] for r in data.values()))
        self.assertTrue(rec["not_generalized_to_Spanish_recipient_readings"])
        t=json.loads((HERE/"stage643-panarium-registry-extension-working-transition.json").read_text())
        self.assertEqual(t["archive_development_groups_relinked"],2)
        self.assertEqual(t["normative_memberships_created"],0)

    def test_earliest_blockers_include_exact_triage_not_manual_acceptance(self):
        n="stage643-earliest-formation-blocker-source-triage"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertEqual(sum(q["group_counts_by_most_difficult_required_check"].values()),q["first_formation_groups_total"])
        self.assertEqual(sum(len(g["pending_development_readings"]) for g in data),q["development_scopes_triaged"])
        self.assertTrue(all(g["hypotheses_only"] for g in data))
        self.assertFalse(q["protected_validation_labels_accessed"] or q["closure_claims"] or q["normative_changes"])

    def test_priority_formation_paths_end_no_frequencies_or_representatives(self):
        n="priority-located-formation-paths"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data=list(map(json.loads,b.splitlines()))
        self.assertEqual({(g["language"],g["first_component"]) for g in data},
            {("de","pro-"),("en","pro-"),("it","pro-"),("fr","-iv")})
        self.assertTrue(q["shared_clam_early_source_pairs_checked_once"])
        t=json.loads((HERE/"stage643-priority-located-formation-paths-transition.json").read_text())
        self.assertEqual((t["new_exact_formations"],t["from_first_formation_blocker_to_frequency_only"],t["newly_finalized_representatives"]),(4,3,0))
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_direct_priority_preserves_distinct_anchor_perspectives(self):
        n="direct-priority-same-reading-cohort"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"edifice","dictation","parjure","vivify","vivification"})
        self.assertEqual(data["dictation"]["first_component"],"-t-:frequentative")
        self.assertEqual(data["parjure"]["first_component"],"per-")
        self.assertEqual(data["vivify"]["family"],"et11:family:viv")
        self.assertEqual(data["vivification"]["first_component"],"-fic-:lexical_compound")
        self.assertEqual(data["vivify"]["stable_model"],data["vivification"]["stable_model"])
        self.assertTrue(all(r["no_membership_or_frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-direct-priority-same-reading-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],5)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_injury_injustice_is_not_the_literal_harm_slot(self):
        n="shared-injuria-and-clamor-exact-english-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"injure","injury","injurious","clamor"})
        self.assertEqual(data["injury"]["reference"][1][2],3)
        self.assertEqual({data[w]["stable_model"] for w in ("injury","injure","injurious")},{"stage643:model:jur:en:prefix:negative:in"})
        self.assertEqual(data["clamor"]["stable_model"],"stage643:model:clam:en:latin-pivot:clamor")
        self.assertTrue(all(r["no_membership_or_frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-shared-injuria-clamor-working-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],4)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_italian_insignia_and_body_size_use_exact_senses(self):
        n="italian-corpulenza-insignia-exact-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"corpulenza","insegna"})
        self.assertEqual(data["corpulenza"]["first_component"],"-ulent-:abundance_adjective")
        self.assertEqual(data["insegna"]["reference"][1][2],1)
        self.assertEqual(data["insegna"]["stable_model"],"stage643:model:sign:it:latin-pivot:insignis")
        self.assertTrue(all(r["no_membership_or_frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-italian-corpulenza-insignia-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],2)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_memory_and_civic_exact_paths_keep_specific_readings(self):
        n="latin-memory-measure-and-civic-exact-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"memorable","mensuration","liberation","pacification"})
        self.assertEqual(data["liberation"]["reference"][1][2],2)
        self.assertEqual(data["memorable"]["stable_model"],"stage643:model:memor:en:latin-pivot:memoro")
        self.assertEqual(data["pacification"]["first_component"],"paci-:lexical_compound")
        self.assertTrue(all(r["no_membership_or_frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-latin-memory-measure-civic-transition.json").read_text())
        self.assertEqual((t["new_exact_formations"],t["from_first_formation_blocker_to_frequency_only"]),(4,4))
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_distinct_historical_assessment_and_laugh_provoking_readings(self):
        n="scots-assessment-and-spanish-laughable-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"modification","risible"})
        self.assertEqual(data["risible"]["reference"][0][1],"DLE 24 sense 2")
        self.assertEqual(data["modification"]["first_component"],"modi-:lexical_compound")
        self.assertTrue(all(r["no_membership_or_frequency_transferred"] for r in data.values()))
        t=json.loads((HERE/"stage643-scots-spanish-working-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],2)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_french_book_noun_stratum_is_not_whole_spelling_or_a_sense_frequency(self):
        n="french-single-head-original-book-frequency"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={r["word"]:r for r in map(json.loads,b.splitlines())}
        self.assertEqual({k:r["exact_book_noun_ipm"] for k,r in data.items()},{"dentifrice":1.28,"pédalage":0.14,"vivarium":0.41})
        self.assertEqual({r[1] for r in data["dentifrice"]["original_book_lemma_POS_rows"]},{"ADJ","NOM"})
        self.assertIn("pacification",q["withheld_native_polysemy_guard"])
        self.assertTrue(all(r["no_specific_sense_frequency_allocated"] for r in data.values()))
        t=json.loads((HERE/"stage643-french-single-book-frequency-transition.json").read_text())
        self.assertEqual((t["new_exact_lexical_intervals"],t["groups_advanced_to_external_competitor_coverage"]),(3,2))
        self.assertEqual(t["specific_senses_assigned_frequency"],0)

    def test_corpus_verb_anchor_requires_the_official_single_pos_reading(self):
        n="corpes-incrementar-single-verb-frequency"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        x,=map(json.loads,b.splitlines())
        self.assertEqual(x["word"],"incrementar")
        self.assertAlmostEqual(x["typed_exact_source_locators"]["es/corpes_xxi.lemma.cleaned_ipm6.json"][0],81.539029)
        self.assertEqual(q["withheld_due_to_additional_official_POS_senses"],["naturaleza","nacionalista"])
        self.assertTrue(x["no_specific_sense_frequency_allocated"])
        t=json.loads((HERE/"stage643-corp-incrementar-frequency-transition.json").read_text())
        self.assertEqual((t["new_exact_lexical_intervals"],t["groups_advanced_to_external_competitor_coverage"]),(1,1))
        self.assertEqual(t["specific_senses_assigned_frequency"],0)

    def test_numbered_reference_does_not_promote_alternate_parent_hints(self):
        from scout_latin_numbered_parent_locators import parse
        self.assertEqual(parse("excedo, I. A. 2. and B. 2."),("excedo",[("I","A","2"),("I","B","2")]))
        self.assertIsNone(parse("excedo, I. A. 2. or B. 2."))
        self.assertIsNone(parse("cf. excedo, I. A. 2."))
        n="stage643-unresolved-numbered-parent-locators"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        self.assertTrue(all(r["each_number_component_present_but_reading_continuity_not_inferred"] for r in map(json.loads,b.splitlines())))
        self.assertEqual(q["assigned_roles_models_memberships_or_frequencies"],0)

    def test_excess_noun_uses_both_exact_classical_boundary_roles(self):
        n="excess-excedo-numbered-boundary-noun"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        x,=map(json.loads,b.splitlines())
        self.assertEqual(x["stable_model"],"stage643:model:ced:en:prefix:out:ex")
        self.assertEqual(x["reference"][-1][-1],["I.A.2.a","I.B.2.a"])
        self.assertTrue(x["no_membership_or_frequency_transferred"])
        t=json.loads((HERE/"stage643-excess-numbered-boundary-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],1)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_contract_construction_and_eruption_follow_numbered_roles(self):
        n="contract-and-eruption-numbered-readings"
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        data={x["word"]:x for x in map(json.loads,b.splitlines())}
        self.assertEqual(set(data),{"contractor","eruzione"})
        self.assertEqual(data["contractor"]["stable_model"],"stage643:model:trah:en:prefix:together:con")
        self.assertEqual(data["contractor"]["reference"][3][-1],["I","B","2"])
        self.assertEqual(data["eruzione"]["stable_model"],"stage643:model:rup:it:prefix:out:ex")
        self.assertEqual(data["eruzione"]["reference"][3][-1],["II"])
        self.assertTrue(all(x["no_membership_or_frequency_transferred"] for x in data.values()))
        t=json.loads((HERE/"stage643-contract-eruption-working-transition.json").read_text())
        self.assertEqual(t["new_exact_formations"],2)
        self.assertEqual(t["newly_finalized_representatives"],0)
        self.assertEqual(t["after"]["scopes_with_exact_lexical_frequency"],t["before"]["scopes_with_exact_lexical_frequency"])

    def test_stage11_registry_extension_preserves_authority_boundaries(self):
        name="stage643-development-registry-extension-rebind-queue"
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        rec=json.loads((HERE/(name+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),rec["output_sha256"])
        self.assertEqual(rec["original_export_last_source_id"],12890)
        self.assertEqual(rec["compatible_archive_ids_outside_earlier_export"],len(b.splitlines()))
        self.assertEqual(sum(rec["by_next_source_action"].values()),len(b.splitlines()))
        self.assertEqual(rec["working_admissions_granted"],0)
        self.assertFalse(rec["protected_validation_source_rows_read_for_comparison"])
        self.assertFalse(rec["production_changed"])

    def test_current_summary_cannot_read_stale_arithmetic_from_equal_size_snapshot(self):
        from compile_stage643_acceptance_readiness import check_current_arithmetic_receipt
        link=json.loads((HERE/"integrated-model-scope-evidence-receipt.json").read_text())
        audit=json.loads((HERE/"experimental-model-index-acceptance-audit.json").read_text())
        calc=json.loads((HERE/"independent-actual-frequency-receipt.json").read_text())
        check_current_arithmetic_receipt(link,audit,calc)
        stale=dict(calc,verified_reviewed_bindings_sha256="0"*64)
        with self.assertRaisesRegex(ValueError,"current reviewed bindings"):
            check_current_arithmetic_receipt(link,audit,stale)

    def test_independent_replay_parallelism_kept_exact_outputs(self):
        d=json.loads((HERE/"stage643-parallel-independent-replay-parity.json").read_text())
        self.assertEqual(len(d["regenerated_outputs_sha256"]),d["regenerated_outputs_byte_identical"])
        self.assertGreaterEqual(d["regenerated_outputs_byte_identical"],35)
        self.assertGreater(d["serial_seconds"],d["parallel_seconds"])
        self.assertFalse(d["archive_coverage_or_linguistic_quality_changed"])
        self.assertFalse(d["production_changed"])

    def test_current_readiness_separates_archival_replay_from_formal_acceptance(self):
        r=json.loads((HERE/"stage643-current-acceptance-readiness.json").read_text())
        self.assertEqual(r["available_archive_groups_reviewed"],4362)
        self.assertEqual(r["actual_archival_lexical_F_scopes"],json.loads((HERE/"independent-actual-frequency-receipt.json").read_text())["scopes"])
        self.assertEqual(r["experimentally_scoped_outside_adverbs_separate"],2)
        self.assertEqual(r["experimentally_scoped_outside_lexical_entries_total"],8)
        self.assertEqual(r["globally_certified_representatives"],0)
        self.assertFalse(r["formal_acceptance"]["stage_completion_claim_permitted"])
        self.assertFalse(r["formal_acceptance"]["approved_independent_test_available"])

    def test_external_lexical_evidence_expanded_without_adding_normative_members(self):
        v=json.loads((HERE/"more-outside-lexical-source-profiles-receipt.json").read_text())
        b=gzip.decompress((HERE/"more-outside-lexical-source-profiles.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),v["output_sha256"])
        self.assertEqual(v["external_exact_readings_supported"],6)
        self.assertEqual(v["exact_positive_lexical_sources"],8)
        y=json.loads((HERE/"bound-more-outside-working-scopes-receipt.json").read_text())
        b=gzip.decompress((HERE/"bound-more-outside-working-scopes.jsonl.gz").read_bytes())
        self.assertEqual(sha256(b).hexdigest(),y["output_sha256"])
        self.assertEqual(y["independent_arithmetic_scopes"],6)
        self.assertTrue(all(not r["normative_membership_added"] and not r["complete_candidate_inventory"] for r in map(json.loads,b.splitlines())))

    def test_alias_recovery_does_not_approve_held_memberships(self):
        names=("stage643-development-family-alias-candidate-routes","stage643-alias-source-bound-model-candidates")
        groups=[]
        for n in names:
            r=json.loads((HERE/(n+"-receipt.json")).read_text())
            b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
            self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
            self.assertFalse(r["production_changed"])
            groups.append(list(map(json.loads,b.splitlines())))
        original={a["stable_archive_scope"]:a for a in groups[0]}
        self.assertEqual(len(original),76)
        self.assertEqual(len(groups[1]),10)
        self.assertTrue(all(len(a["current_possible_family_ids"])==1 and not a["family_membership_assigned"]
                            and not a["root_representation_assigned"] for a in original.values()))
        self.assertTrue(all(a["current_family_routing_candidate"] in original[a["stable_archive_scope"]]["current_possible_family_ids"]
                            and a["no_new_membership_or_rank_assignment"] for a in groups[1]))

    def test_original_subtitle_byte_preimage_is_not_pos_allocation(self):
        name="english-german-historical-subtitle-preimages"
        r=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        q=list(map(json.loads,b.splitlines()))
        self.assertEqual({(a["language"],a["edition"]):a["original_actual_denominator"] for a in q},
                         {("en","2016"):534751689,("en","2018"):690871569,("de","2018"):155349177})
        self.assertTrue(all(a["byte_identical_uncleaned"] and a["published_uncleaned_sha256"]==a["reconstructed_uncleaned_sha256"]
                            for a in q))
        self.assertFalse(r["direct_apportionment_to_lexemes_or_senses"])
        self.assertTrue(all(not h["certified_named_lexeme_pos"] for a in q for h in a["heads"].values()))

    def test_BNC_additional_four_original_sources_have_literal_POS_floors_only(self):
        n="bnc-original-frontier-additional-lexical-doc-floors"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual(r["document_count"],42)
        q={a["word"]:a for a in map(json.loads,b.splitlines())}
        self.assertEqual({w:a["literal_typed_lower_count"] for w,a in q.items()},
                         {"audition":1,"finalize":1,"formal":4,"temporary":9})
        self.assertTrue(all(a["no_full_lexeme_or_specific_sense_IPM_asserted"] and a["F"][0]>0
                            and a["representative"] is None for a in q.values()))

    def test_french_local_suffix_keeps_verified_earliest_prefix_or_pivot(self):
        name="french-original-parent-and-serial-models"
        raw=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        r=json.loads((HERE/(name+"-receipt.json")).read_text())
        self.assertEqual(sha256(raw).hexdigest(),r["output_sha256"])
        self.assertEqual(r["scope_types"],{"exact_French_lexical_parent":14,"French_later_suffix_inherits_first_substantive_event":18})
        x={row["word"]:row for row in map(json.loads,raw.splitlines())}
        def key(word):return x[word]["stable_model"]
        self.assertEqual(key("transporter"),key("transporteur"))
        self.assertEqual(x["transporteur"]["later_French_suffix_not_new_model"],"-eur")
        self.assertEqual(key("local"),key("localiser"))
        self.assertEqual(key("mental"),key("mentalement"))
        self.assertNotEqual(key("séquentiel"),key("conséquemment"))
        self.assertTrue(all(z["model_pool_closed"] is False and z["normative_membership_changed"] is False for z in x.values()))
        r=json.loads((HERE/"french-original-parent-and-serial-typed-frequencies-receipt.json").read_text())
        self.assertEqual(r["verified_original_French_scopes"],30)
        self.assertEqual(r["hold_reasons"]["missing_or_competing_current_POS_head"],2)

    def test_GCIDE_supplementary_donor_role_is_not_a_comparison(self):
        from audit_english_gcide_exact_historical_roles import classify
        self.assertEqual(classify("[Cf. F. r , L. requisitio a searching.]","requisitio"),"comparison_not_direct_Donor")
        self.assertEqual(classify("[L. disruptio , diruptio .]","diruptio"),"explicit_Latin_source_for_exact_reading")
        name="english-gcide-supplementary-first-models"
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        r=json.loads((HERE/(name+"-receipt.json")).read_text())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        x=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(x),54)
        self.assertEqual(len({a["stable_model"] for a in x}),53)
        self.assertFalse(any(a["word"] in {"auditory","requisition"} or a["normative_membership_changed"] or a["model_pool_closed"] for a in x))
        roles=json.loads((HERE/"english-gcide-donor-role-audit-receipt.json").read_text())
        self.assertEqual((roles["exact_historical_entries_audited"],roles["retained_supplementary_documented_routes"]),(262,54))
        self.assertEqual(roles["documentary_role_census"]["comparison_not_direct_Donor"],4)
        q=json.loads((HERE/"bnc-original-supplementary-gcide-floors-receipt.json").read_text())
        self.assertEqual(q["later_English_lexeme_positive_doc_floors"],3)

    def test_Lexique_literal_printed_bound_does_not_impute_missing_rows(self):
        from bind_original_french_book_spelling_caps import literal_cap
        self.assertIsNone(literal_cap("inconnu",[])[0])
        self.assertIsNone(literal_cap("imprimé",[(1,"imprimé","ADJ","0.00","0.07")])[0])
        self.assertEqual(literal_cap("imprimé",[(1,"imprimé","ADJ","0.00","0.00")])[0],0.01)
        name="french-original-book-observed-spelling-caps"
        rec=json.loads((HERE/(name+"-receipt.json")).read_text())
        raw=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),rec["output_sha256"])
        self.assertEqual((rec["original_lines"],rec["minimum_nonzero_printed_book_lemma_IPM"]),(142694,"0.07"))
        self.assertEqual((rec["counts"]["exact_original_book_cap"],rec["counts"]["additional_observed_challenger_strictly_noncompetitive"]),(58,24))
        a=next(q for q in map(json.loads,raw.splitlines()) if q["word"]=="émotionnellement")
        self.assertLess(a["upper_F_after_book_witness"],a["current_approved_model_floor"])
        self.assertTrue(a["no_fabricated_zero_for_omission"] and a["no_membership_granted"])
        rank=json.loads((HERE/"cross-source-model-frontier-ranking-receipt.json").read_text())
        self.assertEqual(rank["original_french_book_literal_caps_consumed"],58)
        self.assertEqual(rank["globally_picked_representatives"],0)

    def test_counterfactual_only_prioritizes_unresolved_source_collection(self):
        name="stage643-frequency-evidence-target-plan"
        q=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        self.assertEqual(q["observed_open_challenger_questions"],1010)
        self.assertEqual(q["categories_of_unresolved_questions"]["working_observed_group_single_category_suffices"],166)
        self.assertTrue(all(r["unknown_ipm_not_imputed"] and not r["new_model_or_membership_assigned"]
                            for r in map(json.loads,b.splitlines())))
        p=json.loads((HERE/"wacky-outside-exact-original-spelling-census-receipt.json").read_text())
        self.assertEqual(sum(x["numbers"]["positive_original_raw_lemma_record"] for x in p["covered_language_cases"].values()),201)
        self.assertTrue(p["exact_bucket_frequency_never_a_whole_lexical_assignment"])

    def test_clitic_verbal_form_not_a_model_and_other_POS_is_not_removed(self):
        n="italian-outside-clitic-forms-not-models"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        p={q["word"]:q for q in map(json.loads,b.splitlines())}
        prior={"informarla","informarle","informarli","informarlo","informarvi",
               "rifletterci","riflettermi","rifletterti","riflettervi"}
        donare={"donargli","donarla","donarle","donarlo","donarmi","donarne"}
        self.assertTrue(prior | donare <= p.keys())
        self.assertEqual({p[w]["exact_base_verb"] for w in donare},{"donare"})
        self.assertEqual({p[w]["model"] for w in donare},{"stage643:model:da:it:latin-pivot:donum"})
        self.assertTrue(all(p[w]["POS"]=="verb" and p[w]["native_form_loci"] for w in donare))
        self.assertEqual(len(b.splitlines()),r["form_only_routes"])
        self.assertEqual(tuple(p[w]["exact_base_verb"] for w in ("informarlo","informarle")),("informare","informare"))
        self.assertTrue(all(q["other_POS_reading_not_excluded"] and q["no_archive_member_removed"] and q["no_frequency_reassigned"] for q in p.values()))
        q=json.loads((HERE/"cross-source-model-frontier-ranking-receipt.json").read_text())
        self.assertEqual(q["italian_external_verb_form_only_routes_consumed"],r["form_only_routes"])
        for a in map(json.loads,gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes()).splitlines()):
            for q in a["observed_outside_candidates"]:
                if q["key"] in {"informarle","informarlo"}:
                    self.assertTrue(q["every_observed_reading_is_grammatical_only"])
                    self.assertFalse(q["can_overtake_current_floor"])

    def test_WaC_attested_form_range_remains_conditional(self):
        n="wacky-open-attested-preimage-conditional-floors"
        q=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),q["output_sha256"])
        a=list(map(json.loads,b.splitlines()))
        self.assertEqual(len(a),204)
        self.assertEqual(sum(x["would_be_strictly_lower_if_preimage_complete"] for x in a),35)
        self.assertTrue(all(x["candidate_or_representative_not_removed"] and x["unseen_orthographical_aliases_or_original_lemmatization_remain_open"] for x in a))

    def test_bound_French_shared_historical_branches_do_not_choose_open_competitor(self):
        name="french-extended-verified-latin-bridges"
        r=json.loads((HERE/(name+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(name+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual((r["exact_first_branches_documented"],set(r["native_article_branch_not_silently_changed"])),(47,{"10419"}))
        q=json.loads((HERE/"french-extended-verified-latin-bridge-typed-frequencies-receipt.json").read_text())
        self.assertEqual(q["verified_original_French_scopes"],46)
        rankings=map(json.loads,gzip.decompress((HERE/"cross-source-model-frontier-ranking.jsonl.gz").read_bytes()).splitlines())
        z=next(x for x in rankings if x["model"]=="stage643:model:strig:fr:prefix:together:con")
        excluded={a["key"]:a for a in z["observed_outside_candidates"] if a["key"] in {"contraindre","contrainte"}}
        self.assertEqual(set(excluded),{"contraindre","contrainte"})
        self.assertTrue(all(not a["can_overtake_current_floor"] and a["every_observed_reading_is_grammatical_or_owner_excluded"] for a in excluded.values()))
        self.assertTrue(all(any(w["no_normative_competition_in_this_exact_owner_excluded_lexical_role"] for w in a["observations"]) for a in excluded.values()))
        self.assertIsNone(z["final_representative"])

    def test_BNC_document_specific_raw_shape_binds_only_positive_PoS(self):
        n="bnc-document-wordform-reconciled-lexical-floors"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual((r["anchored_documents_with_all_independent_controls_equal"],r["joint_original_positive_POS_lower_bounds"]),(674,78))
        w={q["word"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual((w["natural"]["number_of_labeled_words_safe_lower"],w["conversation"]["number_of_labeled_words_safe_lower"]),(585,473))
        self.assertTrue(all(q["source_full_lexeme_or_sense_freq_not_asserted"] and q["no_frequency_fixed_for_omissions"] for q in w.values()))
        self.assertTrue(all(sum(x[-1] for x in a["matched_document_and_raw_wordform_loci"])==a["number_of_labeled_words_safe_lower"]
                            and all(0<x[-1]<=x[-2] for x in a["matched_document_and_raw_wordform_loci"]) for a in w.values()))

    def test_frequency_model_floors_keep_distinct_held_French_challengers(self):
        n="french-strig-con-observed-competitive-horizon"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        h={q["word"] for q in map(json.loads,b.splitlines()) if q["demonstrably_beats_documented_incumbent_if_admitted"]}
        self.assertEqual(h,{"contrainte","contraindre"})
        self.assertTrue(all(q["no_normative_inclusion_awarded"] and q["archive_IPM_not_overwritten"] for q in map(json.loads,b.splitlines())))
        e=json.loads((HERE/"stage643-frequency-only-rebased-model-frontier-receipt.json").read_text())
        self.assertEqual((e["unchanged_documented_lexical_model_scopes"],e["unchanged_explicit_dictionary_routes"],e["outside_route_decisions_updated"]),(805,1528,1))
        self.assertTrue(e["source_spelling_intervals_not_altered"])

    def test_Italian_head_uses_only_unambiguous_original_noun_wordforms(self):
        n="italian-original-subtitle-frontier-noun-frequencies"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        self.assertEqual((r["original_source_titles_verified"],r["exact_scoped_Italian_original_noun_lower_frequency_profiles"]),(55829,5))
        w={q["word"]:q for q in map(json.loads,b.splitlines())}
        self.assertEqual(set(w["scrittura"]["original_morphological_noun_only_surface_loci"]),{"scritture"})
        self.assertEqual(w["scrittura"]["exact_raw_context_occurrence_floor"],161)
        self.assertTrue(all(a["no_single_sense_freq_is_asserted"] and a["F"][0]>0 for a in w.values()))
        n="three-language-old-frequency-frontier-typed-evidence"
        j=json.loads((HERE/(n+"-receipt.json")).read_text())
        x=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(x).hexdigest(),j["output_sha256"])
        self.assertEqual(j["exact_independent_source_PoS_lanes"],10)
        z={(r["language"],r["word"]):r for r in map(json.loads,x.splitlines())}
        self.assertIn("https://www.duden.de/rechtschreibung/Regression",z["de","Regression"]["reference"])
        self.assertNotIn(("de","Attraktion"),z)
        self.assertTrue(all(a["no_specific_sense_frequency_allocated"] for a in z.values()))

    def test_classical_explicit_participle_retains_original_prefix(self):
        n="exact-classical-participle-parent-bridges"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        x={(a["language"],a["word"]):a for a in map(json.loads,b.splitlines())}
        self.assertEqual((r["corpus_publisher_unique_explicit_participle_parent_heads"],len(x)),(678,12))
        self.assertEqual(x["it","corretto"]["first_component"],"con-")
        self.assertEqual(x["en","erect"]["first_component"],"ex-")
        self.assertTrue(all(not q["normative_membership_changed"] and not q["independent_wordform_is_not_promoted_to_derivative"] for q in x.values()))
        b=json.loads((HERE/"bnc-document-participial-supplement-lexical-floors-receipt.json").read_text())
        self.assertEqual(b["joint_original_positive_POS_lower_bounds"],7)

    def test_old_spanish_audienciero_does_not_become_current_representative(self):
        n="spanish-audientia-historic-competitor"
        r=json.loads((HERE/(n+"-receipt.json")).read_text())
        b=gzip.decompress((HERE/(n+".jsonl.gz")).read_bytes())
        self.assertEqual(sha256(b).hexdigest(),r["output_sha256"])
        q,=map(json.loads,b.splitlines())
        self.assertEqual(q["word"],"audienciero")
        self.assertTrue(q["modern_ordinary_admissibility_not_certified"] and q["archival_membership_not_added"])
        self.assertFalse(r["search_exhaustive"])

    def test_independent_review_packet_metadata_is_unrated(self):
        p=json.loads((HERE/"stage643-independent-validation-metadata-preflight.json").read_text())
        self.assertEqual((p["candidate_spellings"],p["independent_review_finished"]),(2569,0))
        self.assertTrue(p["none_of_candidate_or_rating_files_opened"])
        self.assertFalse(p["reviewed_closed_scientific_test_available"])

if __name__=="__main__":
    unittest.main()

# Also run the shared-source and terminal-redirect tests in the named CI module.
if __name__ == "test_model_frequency_643":
    from test_shared_formation_graph import SharedFormationGraphTests, TerminalLinksTests, WholeGroupBundlesTests
    from test_stage643_incremental_preview import Stage643IncrementalPreviewTests

class ObservedWorkingRepresentativeTest(unittest.TestCase):
    def test_selected_working_representatives_are_reproducible(self):
        from select_stage643_observed_representatives import verify,apply_to_observed_groups
        counts=verify(HERE)
        self.assertEqual(counts["working_representatives_selected"],11)
        self.assertEqual(counts["models_examined"],1035)
        self.assertEqual(counts["documented_subpool_unique_positive_leaders"],542)
        groups=apply_to_observed_groups(HERE)
        self.assertEqual(len(groups),1035)
        self.assertEqual(sum(q["working_representative"] is not None for q in groups),11)
        self.assertTrue(all(not q["global_representative_certified"] for q in groups))
    def test_observed_frontier_requires_strict_upper_bound(self):
        from select_stage643_observed_representatives import outside_clear
        q=dict(can_overtake_current_floor=False,documented_separate_model=None,every_observed_reading_is_excluded_from_this_model_only=False,every_observed_reading_is_grammatical_or_owner_excluded=False,exact_source_consolidated_F=None,highest_observed_ceiling=10)
        self.assertFalse(outside_clear(q,"test",10))
        self.assertTrue(outside_clear(q,"test",10.01))
        self.assertFalse(outside_clear({**q,"can_overtake_current_floor":True},"test",10.01))

class WorkingRegistryTest(unittest.TestCase):
    def test_all_bound_models_have_working_registry_records(self):
        from register_stage643_working_representatives import verify,apply_to_working_groups
        counts=verify(HERE)
        self.assertEqual(counts["models"],1035)
        self.assertEqual(counts["working_representatives"],550)
        self.assertEqual(counts["observed_frontier_selected"],11)
        self.assertEqual(counts["new_documented_competitor_holds"],4)
        self.assertEqual(counts["unselected"],485)
        groups=apply_to_working_groups(HERE)
        self.assertEqual(len(groups),1035)
        self.assertEqual(sum(q["working_representative"] is not None for q in groups),550)
        self.assertTrue(all(not q["global_representative_certified"] for q in groups))
        self.assertTrue(all(q["working_representative"] is None for q in groups if q["new_competitor_holds"]))

    def test_exact_low_spelling_caps_do_not_delete_members(self):
        from register_stage643_working_representatives import NAME,apply_to_working_groups
        p=json.loads((HERE/NAME).read_text());groups={g["model"]:g for g in apply_to_working_groups(HERE)}
        self.assertEqual(len({c["model"] for c in p["additional_spelling_caps"]}),12)
        for c in p["additional_spelling_caps"]:
            g=groups[c["model"]]
            self.assertIn(c["scope"],g["archived_scopes_retained"])
            self.assertLess(c["F_spelling_upper"],g["working_representative"]["F"][0])

class RecoveredAuditLexicalFrequencyTest(unittest.TestCase):
    def test_scoped_recovered_audit_frequency_selects_only_existing_singletons(self):
        from apply_stage643_audit_ledger_representatives import verify
        r=verify(HERE)
        self.assertEqual((r["models"],r["working_representatives"],r["new_frequency_certificates"],r["conditional_representatives"],r["without_even_conditional_candidate"]),(1035,594,44,195,246))
        self.assertEqual(r["unselected"],441)

class IncrementalDevelopmentLedgerTest(unittest.TestCase):
    def test_merge_formation_packets_without_replacing_previous_scopes(self):
        from integrate_stage643_development_ledger import build
        stats,models,groups=build(HERE)
        self.assertEqual(stats["newly_integrated_documented_scopes"],62)
        self.assertEqual(stats["additional_documentary_scope_count"],10)
        self.assertEqual(len(models),stats["total_bound_models"])
        self.assertEqual(len(groups),4362)
        self.assertEqual(sum(x["counts"]["total_retained"] for x in groups),8224)
        self.assertEqual(stats["global_representatives_certified"],0)
        self.assertFalse(stats["production_changed"])
        self.assertEqual(sum(bool(x.get("working_representative")) for x in models),stats["working_representatives"])

class IncrementalSingletonFrequencyTest(unittest.TestCase):
    def test_select_typed_frequency_for_existing_nominees(self):
        from apply_stage643_incremental_frequency_delta import derive
        stats,models,groups=derive(HERE)
        self.assertEqual(stats["total_bound_models"],1070)
        self.assertEqual(stats["working_representatives"],608)
        self.assertEqual(stats["conditional_representatives"],202)
        self.assertEqual(stats["additional_frequency_certificates"],14)
        self.assertEqual(len(groups),4362)
        self.assertEqual(sum(g["counts"]["total_retained"] for g in groups),8224)
        self.assertEqual(stats["global_representatives_certified"],0)

class DirectedFormationAndHeadFrequencyTest(unittest.TestCase):
    def test_scoped_derivations_and_single_head_frequency(self):
        from apply_stage643_directed_formation_delta import derive
        stats,models,groups=derive(HERE)
        self.assertEqual(stats["total_bound_models"],1197)
        self.assertEqual(stats["recovered_new_bound_models"],61)
        self.assertEqual(stats["documented_scope_count"],1717)
        self.assertEqual(stats["recovered_formation_certificates"],100)
        self.assertEqual(stats["recovered_native_frequency_certificates"],73)
        self.assertEqual(stats["german_original_new_bound_models"],66)
        self.assertEqual(stats["german_original_formation_certificates"],114)
        self.assertEqual(stats["german_original_head_frequency_certificates"],41)
        self.assertEqual(stats["directed_formation_certificates"],16)
        self.assertEqual(stats["single_head_frequency_certificates"],33)
        self.assertEqual(stats["archived_native_head_frequency_certificates"],27)
        self.assertEqual(stats["working_representatives"],608+stats["newly_selected_working_representatives"]-stats["withdrawn_working_representatives"])
        self.assertGreaterEqual(stats["newly_selected_working_representatives"],33)
        self.assertEqual(len(groups),4362)
        self.assertEqual(sum(g["counts"]["total_retained"] for g in groups),8224)
        self.assertEqual(stats["global_representatives_certified"],0)
        print("DIRECTED_FORMATION_RECEIPT",json.dumps(stats,sort_keys=True))

    def test_refresh_complete_source_bundles_after_integration(self):
        from apply_stage643_directed_formation_delta import derive
        from prioritize_stage643_complete_source_bundles import current_bundle
        stats,_,groups=derive(HERE)
        plans,receipt=current_bundle(HERE,groups)
        self.assertEqual(receipt["group_census"],stats["first_blocker_counts"]["earliest_model_documentation_needed"])
        self.assertEqual(receipt["group_census"],receipt["groups_with_source_route_for_every_pending_scope"]+receipt["groups_retained_without_complete_routing"])
        self.assertEqual(len(plans),receipt["groups_with_source_route_for_every_pending_scope"])
        self.assertGreater(len(plans),0)
        pending={g["old_model"]:set(g["scopes_awaiting_current_formative_proof"]) for g in groups}
        for plan in plans:
            covered={scope for lookup in plan["ranked_source_lookups"] for scope in lookup["recipient_scopes"]}
            self.assertEqual(covered,pending[plan["archived_group"]])
        self.assertEqual(receipt["automatic_formation_or_membership_decisions"],0)
        print("CURRENT_SOURCE_BUNDLES_RECEIPT",json.dumps(receipt,sort_keys=True))

    def test_archived_native_head_frequency_keeps_exact_scopes_and_intervals(self):
        from apply_stage643_directed_formation_delta import derive, HEAD_PACKET
        packet=json.loads((HERE/HEAD_PACKET).read_text())
        stats,models,groups=derive(HERE)
        ids={r["scope"] for r in packet["records"]}
        self.assertEqual(len(ids),27)
        self.assertEqual(sum(len(r["observations"]) for r in packet["records"]),33)
        pending={i for g in groups for i in g["scopes_awaiting_typed_frequency_proof"]}
        self.assertFalse(ids & pending)
        self.assertTrue(all(not r["global_representative_certified"] for r in models))
        self.assertEqual(sum(g["counts"]["total_retained"] for g in groups),8224)

    def test_german_original_keeps_exact_formation_and_frequency_scopes(self):
        from apply_stage643_directed_formation_delta import derive,GERMAN_PACKET,GERMAN_FREQ,GERMAN_SOURCE_SHA256
        formation=json.loads((HERE/GERMAN_PACKET).read_text()); frequency=json.loads((HERE/GERMAN_FREQ).read_text())
        stats,models,groups=derive(HERE)
        forms={r["scope"]:r for r in formation["records"]};freq={r["scope"]:r for r in frequency["records"]}
        self.assertEqual(len(forms),114);self.assertEqual(len(freq),41)
        self.assertEqual(sum(len(r["observations"]) for r in freq.values()),78)
        self.assertEqual(formation["source_locks"]["german-original.gz"],GERMAN_SOURCE_SHA256)
        self.assertEqual(frequency["dictionary_archive_sha256"],GERMAN_SOURCE_SHA256)
        self.assertEqual(frequency["source_scan"]["source_rows"],1344153)
        self.assertTrue(all(not r["membership_changed"] and not r["frequency_transferred"] and r["development_only"] for r in forms.values()))
        self.assertTrue(all(r["source_capture"]["record_sha256"]==r["source_capture"]["raw_sha256"] for r in forms.values()))
        self.assertTrue(all(len(r["head_evidence"])==1 and len(r["head_evidence"][0]["exact_slots"])==1 for r in freq.values()))
        pending={i for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
        self.assertFalse(forms.keys() & pending)
        pending_freq={i for g in groups for i in g["scopes_awaiting_typed_frequency_proof"]}
        self.assertFalse(freq.keys() & pending_freq)
        models_by_scope={i:r["model"] for r in models for i in r.get("archived_scopes_retained",[])}
        self.assertTrue(all(models_by_scope[i]==r["documented_model"] for i,r in forms.items()))
        self.assertEqual(sum(g["counts"]["total_retained"] for g in groups),8224)
        self.assertTrue(all(not r["global_representative_certified"] for r in models))

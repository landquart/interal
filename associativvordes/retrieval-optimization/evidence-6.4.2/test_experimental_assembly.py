import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import unittest
from build_experimental_evidence import SCHEMA
from lookup_stage642 import lookup
from exact_affix_gate import assess
from triage_evidence_scopes import documented_status

HERE=Path(__file__).parent

class EvidencePolicy(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)
        self.f="et11:family:vest"
        self.key=(self.f,"fr","test")
        self.db.execute("INSERT INTO original_owner_decision VALUES (?,?,?,?,?,?,?,?)",("x",*self.key,"L","S","excluded","{}"))
        self.db.execute("INSERT INTO scoped_batch_outcome VALUES (?,?,?,?,?,?,?,?,?)",("e",*self.key,"L","S","confirmed","frequency_hold","{}"))
        self.db.execute("INSERT INTO source_article_slot VALUES (?,?,?,?,?,?,?,?)",(*self.key,"sha",10,0,"evidence_confirmed","{}"))
        self.db.execute("INSERT INTO source_article_slot VALUES (?,?,?,?,?,?,?,?)",(*self.key,"sha",10,1,"requires_review","{}"))
    def test_owner_precedes_review_without_transferring(self):
        self.assertEqual(lookup(self.db,*self.key,"L","S")["exact_resolution"]["verdict"],"exact_owner_exclusion")
        self.assertEqual(lookup(self.db,*self.key,"L","S2")["exact_resolution"]["verdict"],"insufficient_exact_evidence")
        self.assertIsNone(lookup(self.db,*self.key)["exact_resolution"])
    def test_article_slot_no_homonym_transfer(self):
        self.assertEqual(lookup(self.db,*self.key,source=("sha",10,0))["exact_resolution"]["verdict"],"evidence_confirmed")
        self.assertEqual(lookup(self.db,*self.key,source=("sha",10,1))["exact_resolution"]["verdict"],"requires_review")
        self.assertEqual(lookup(self.db,*self.key,source=("wrong",10,0))["exact_resolution"]["verdict"],"insufficient_exact_evidence")
        with self.assertRaises(ValueError):lookup(self.db,*self.key,"L")
    def test_graph_and_morphology_do_not_decide_membership(self):
        self.assertEqual(documented_status("anchored_glemm_definitions",{"direction_proven":False}),"morphology_no_direction")
        self.assertEqual(documented_status("native_graph",{}),"graph_only_until_article_binding")
    def test_exact_affix_guard(self):
        a={"base":"bright","word":"brightly","language":"en","seed":{"source_pos":"adj"},
           "source":{"pos":"adv","glosses":[["In a bright manner."]],"template":{"name":"suffix","args":{"1":"en","2":"bright","3":"ly"}}}}
        self.assertEqual(assess(a),"one_exact_slot_with_explicit_base")
        a["source"]["glosses"].append(["A separate reading"])
        self.assertEqual(assess(a),"multiple_or_missing_exact_readings")
        a["word"]="unrelatedly"
        self.assertEqual(assess(a),"base_mutation_or_unverified_boundary")

class Receipts(unittest.TestCase):
    def test_assembly_archives_and_languages(self):
        r=json.loads((HERE/"experimental-evidence.json").read_text())
        self.assertEqual(set(r["languages"]),{"de","en","es","fr","it","ru"})
        self.assertEqual(r["source_archive_counts"]["archive"],{"confirmed":12876,"excluded":14})
        self.assertEqual(r["source_archive_counts"]["archive_crosswalk"]["source_bound_live_family_unassigned"],108)
        self.assertEqual(sum(r["source_archive_counts"]["archive_crosswalk"].values()),7330)
        self.assertEqual(r["distinct_additional_layer_pairs"],43615)
        self.assertEqual(sum(n for _,class_,n in r["candidate_pair_counts"] if class_=="additional_to_four_baseline_layers"),16971)
        self.assertFalse(r["production_changed"])
    def test_english_and_archive_removals_replay(self):
        for f,rec,k,n in (
          ("english-affix-reading-decisions.jsonl.gz","english-affix-reading-decisions-receipt.json","uncompressed_sha256",15),
          ("archive-removal-reasons-108.jsonl.gz","archive-removal-reasons-receipt.json","output_uncompressed_sha256",108)):
            contents=gzip.decompress((HERE/f).read_bytes())
            proof=json.loads((HERE/rec).read_text())
            self.assertEqual(sha256(contents).hexdigest(),proof[k]);self.assertEqual(len(contents.splitlines()),n)
        r=json.loads((HERE/"archive-removal-reasons-receipt.json").read_text())
        self.assertEqual(r["classes"],{"frequency_only":30,"provisional_form_screen":76,"author_scope_or_archived":2})
    def test_exact_archive_boundary_new_policy_scope(self):
        def read(name):
            return gzip.decompress((HERE/name).read_bytes())
        rec=json.loads((HERE/"finite-archive-boundary-decisions-receipt.json").read_text())
        data=read("finite-archive-boundary-decisions.jsonl.gz")
        self.assertEqual(sha256(data).hexdigest(),rec["output_uncompressed_sha256"])
        x={r["id"]:r for r in map(json.loads,data.splitlines())}
        self.assertEqual(len(x),76)
        self.assertEqual(rec["outcomes"],{"documentary_non_deformation_supported":22,"non_deformation_refuted_proposed":45,"insufficient_exact_non_deformation_evidence":9})
        self.assertEqual(x["et11:membership:10847"]["current_paradigm_form_when_needed"],"résolvons")
        self.assertTrue(all(not r["reattached_to_working_register"] for r in x.values()))
        other=read("exact-methodology-exclusion-controls.jsonl.gz")
        self.assertEqual(sha256(other).hexdigest(),rec["exact_methodology_controls_sha256"])
        rows=list(map(json.loads,other.splitlines()))
        self.assertEqual([(r["word"],r["locator"]["slot"]) for r in rows],[("reja",0),("reja",1)])
        self.assertTrue(all(r["locator"]["line"]==886592 for r in rows))
    def test_classical_source_readings_do_not_admit_members(self):
        from bind_classical_review import decode_key, normalized
        self.assertEqual(decode_key("lo/gos2"), normalized("λόγος"))
        self.assertEqual(decode_key("*a)qh=na"), normalized("Ἀθῆνα"))
        self.assertIsNone(decode_key("lo/gos pref"))
        r=json.loads((HERE/"classical-reading-review-receipt.json").read_text())
        self.assertEqual(len(r["verified_greek_shards"]),27)
        self.assertEqual(r["greek_unique_donors"],44)
        self.assertFalse(r["effective_membership_changed"])
        for f,key,n in (
          ("greek-exact-classical-heads-144.jsonl.gz","greek_scope_sha256",144),
          ("documented-full-loans-4.jsonl.gz","full_loan_scope_sha256",4)):
            data=gzip.decompress((HERE/f).read_bytes())
            self.assertEqual(sha256(data).hexdigest(),r[key])
            rows=list(map(json.loads,data.splitlines()))
            self.assertEqual(len(rows),n)
            self.assertTrue(all(not row["published_membership_changed"] for row in rows))
            if n==144:
                self.assertEqual(sum(bool(x["lsj_entries"]) for x in rows),137)
                self.assertTrue(all(x["membership_status"]=="insufficient" for x in rows))
            else:
                status={x["word"]:x["status"] for x in rows}
                self.assertTrue(status["muséum"].startswith("excluded"))
                self.assertEqual(status["astrología"],"insufficient_exact_family_correspondence")
                self.assertTrue(status["materia"].endswith("outside_associative_scope"))

    def test_graph_source_replay_never_promotes_membership(self):
        carrier=json.loads((HERE/"full-carrier-reopening-receipt.json").read_text())
        self.assertEqual(carrier["worklist"],4488)
        self.assertEqual(sum(carrier["total_by_lane"].values()),4488)
        one=json.loads((HERE/"one-hop-historical-donor-review-receipt.json").read_text())
        self.assertEqual(sum(one["total_by_lane"].values()),1034)
        self.assertFalse(one["production_changed"])
        multi=json.loads((HERE/"multihop-reopened-articles-receipt.json").read_text())
        totals={}
        for _,k,n in multi["depth_by_lane"]:
            totals[k]=totals.get(k,0)+n
        self.assertEqual(totals,{"article_chain_unique_heads_current_boundary_pending":646,
             "intermediate_article_has_no_independent_lexical_reading":65,
             "intermediate_lexeme_or_sense_binding_still_needed":5330,
             "terminal_lexeme_or_sense_binding_still_needed":64})
        self.assertEqual(sum(multi["raw_source_requests"].values()),6793)
        self.assertEqual(multi["paths"],multi["pairs"])
        self.assertEqual(sum(totals.values()),6105)
        self.assertFalse(multi["effective_membership_changed"])

    def test_living_family_boundaries_documented_without_authorizing(self):
        r=json.loads((HERE/"reviewed-current-forms-receipt.json").read_text())
        data=gzip.decompress((HERE/"reviewed-current-forms-59.jsonl.gz").read_bytes())
        self.assertEqual(sha256(data).hexdigest(),r["output_uncompressed_sha256"])
        rows=list(map(json.loads,data.splitlines()))
        self.assertEqual(len(rows),59)
        self.assertEqual(r["evidence_status"],{"confirmed_documentary_current_correspondence":56,
                         "documentary_term_support_lexicalization_not_granted":3})
        self.assertEqual(len(r["frequency_sources_sha256"]),11)
        for x in rows:
            self.assertFalse(x["official_scope_id_assigned"])
            self.assertFalse(x["model_assigned"])
            self.assertFalse(x["published_membership_changed"])
            self.assertEqual(x["source_reading"]["slot"],0)
            self.assertTrue(all(h["spelling"]==x["word"] and h["source_ipm"]>0 for h in x["spelling_observations"]))
            self.assertEqual(x["frequency_state"],"spelling_ipm_only_no_sense_ipm" if x["spelling_observations"] else "frequency_hold")
        for x in rows:
            if x["word"]=="luogonatività":
                self.assertIn("treccani.it",x["second_source"]["url"])
                self.assertIn("nativo del luogo",x["documentary_alignment"])

    def test_pending_native_readings_adjudicated_by_exact_source_only(self):
        r=json.loads((HERE/"remaining-native-batch-decisions-receipt.json").read_text())
        raw=gzip.decompress((HERE/"remaining-native-batch-decisions-240.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),r["output_uncompressed_sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(len(rows),240)
        self.assertEqual(r["counts"],{"confirmed_documentary_current_correspondence":105,"insufficient_evidence":135})
        for x in rows:
            self.assertTrue(x["reason"])
            self.assertFalse(x["published_membership_changed"])
            self.assertFalse(x["stable_registry_id_assigned"])
        status={(x["word"],x["source"]["pos"],x["source"]["slot"]):x["disposition"] for x in rows}
        self.assertEqual(status["conocedor","noun",0],"insufficient_evidence")
        self.assertEqual(status["conocedor","adj",0],"confirmed_documentary_current_correspondence")
        self.assertEqual(status["harropea","noun",0],"insufficient_evidence")
        self.assertEqual(status["herropea","noun",0],"confirmed_documentary_current_correspondence")

    def test_morphology_orientation_and_independently_reviewed_readings(self):
        g=json.loads((HERE/"glemm-definition-route-receipt.json").read_text())
        self.assertEqual(g["pairs"],3039)
        self.assertEqual(g["exact_glemm_rows"],2037)
        self.assertEqual(sum(n for _,k,n in g["counts"] if k=="reverse_definition_not_derivational_proof"),14)
        a=json.loads((HERE/"glemm-independent-article-receipt.json").read_text())
        self.assertEqual(a["claims_reopened"],2939)
        self.assertEqual(a["unique_queries_ready"],19)
        for f,p,states in (
          ("finite-glemm-reading-decisions-19.jsonl.gz","finite-glemm-reading-decisions-receipt.json",
           {"confirmed_documentary_current_correspondence":14,"insufficient_evidence":5}),
          ("archive-boundary-addendum-9.jsonl.gz","archive-boundary-addendum-receipt.json",
           {"documentary_non_deformation_supported":2,"non_deformation_refuted_proposed":1,"unresolved_national_boundary":6})):
            doc=gzip.decompress((HERE/f).read_bytes())
            rec=json.loads((HERE/p).read_text())
            self.assertEqual(sha256(doc).hexdigest(),rec["sha256"])
            self.assertEqual(rec.get("states",rec.get("result_counts")),states)
            self.assertEqual(len(doc.splitlines()),sum(states.values()))

    def test_nested_routes_only_use_exact_modern_components(self):
        p=json.loads((HERE/"nested-article-route-receipt.json").read_text())
        self.assertEqual(p["pairs"],759)
        self.assertEqual(p["unique_raw_articles"],659)
        self.assertEqual(sum(p["route_states"].values()),692)
        result=json.loads((HERE/"nested-terminal-boundary-receipt.json").read_text())
        raw=gzip.decompress((HERE/"nested-terminal-boundary-results.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),result["sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(sum(len(x["route_witness_sha256"]) for x in rows),103)
        self.assertEqual(result["statuses"],{"insufficient_evidence":74,"confirmed_documentary_current_correspondence":20,
                          "documented_deformation_exact_agricultural_reading":1})
        self.assertTrue(all(not r["published_membership_changed"] for r in rows))
        a={r["word"]:r for r in rows}
        self.assertIsNotNone(a["Fremdkörper"]["source_reading"]["current_component_template_slot"])
        self.assertEqual(a["hazaña"]["evidence_status"],"insufficient_evidence")
        self.assertEqual(a["reja"]["evidence_status"],"documented_deformation_exact_agricultural_reading")

    def test_reopened_source_gap_and_six_language_worklist(self):
        p=json.loads((HERE/"finite-source-gap-decisions-receipt.json").read_text())
        raw=gzip.decompress((HERE/"finite-source-gap-decisions-34.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),p["sha256"])
        rows=list(map(json.loads,raw.splitlines()))
        self.assertEqual(len(rows),34)
        self.assertEqual(p["exact_verified_readings"],8)
        self.assertTrue(all(not x["canonical_membership_changed"] for x in rows))
        by_title={(x["query"],x["word"]):x for x in rows}
        self.assertEqual(by_title["et11:element:anim","Alma"]["exact_verified_slots"],[])
        self.assertEqual(by_title["root:interal:dar:give","Donation"]["exact_verified_slots"],[])
        h=json.loads((HERE/"supplementary-historical-native-receipt.json").read_text())
        self.assertEqual(h["historical_witnesses"],231)
        self.assertEqual(h["at_least_one_native_raw_article_verified"],215)
        edge=json.loads((HERE/"exact-carrier-family-edges-receipt.json").read_text())
        e=gzip.decompress((HERE/"exact-carrier-family-edges-29.jsonl.gz").read_bytes())
        self.assertEqual(sha256(e).hexdigest(),edge["sha256"])
        self.assertEqual(edge["statuses"],{"cited_component_does_not_establish_this_family":27,
                         "independent_existing_root_route_do_not_transfer":2})
        c=json.loads((HERE/"added-pair-evidence-census-receipt.json").read_text())
        self.assertEqual(c["pairs"],16971)
        self.assertEqual(set(l for l,_,_ in c["by_language_and_pair_disposition"]),{"de","en","es","fr","it","ru"})
        self.assertEqual(sum(n for _,_,n in c["by_language_and_pair_disposition"]),16971)
        for l,d in c["published_scope_projection"].items():
            raw=gzip.decompress((HERE/d["file"]).read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),d["sha256"])
            self.assertEqual(len(raw.splitlines()),d["rows"])
        self.assertEqual(sum(d["rows"] for d in c["published_scope_projection"].values()),16971)
        self.assertEqual(c["published_membership_changes"],0)
        self.assertFalse(c["completed_independent_linguistic_validation"])

    def test_owner_exact_boundary_response_keeps_distinct_lexical_type_reason(self):
        h=json.loads((HERE/"owner-boundary-response-642-receipt.json").read_text())
        raw=gzip.decompress((HERE/"owner-boundary-response-642.jsonl.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),h["uncompressed_sha256"])
        rows={r["word"]:r for r in map(json.loads,raw.splitlines())}
        self.assertEqual(h["remaining_exact_readings"],[])
        self.assertEqual([r["word"] for r in rows.values() if r["accept_current_boundary"]],["restreindre"])
        self.assertEqual(h["excluded"],5)
        self.assertTrue(all(not x["production_release_allowed"] and not x["published_membership_changed"] for x in rows.values()))
        self.assertEqual(rows["naître"]["owner_reason_code"],"not_a_derivative")
        self.assertEqual(rows["naître"]["experimental_membership_research_status"],"owner_excluded_not_a_derivative")
        self.assertTrue(all(x["owner_reason_code"] is None for w,x in rows.items() if w!="naître"))

    @unittest.skipUnless(os.environ.get("INTERAL_EVIDENCE_SQLITE"),"full locked data verified with explicit artifact")
    def test_actual_scope_controls(self):
        with sqlite3.connect(Path(os.environ["INTERAL_EVIDENCE_SQLITE"]).resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchone(),("ok",))
            self.assertIsNone(db.execute("pragma foreign_key_check").fetchone())
            self.assertEqual(lookup(db,"et11:family:vest","fr","transvestite","et11:lexeme:12948","et11:sense:12948")["exact_resolution"]["verdict"],"exact_owner_exclusion")
            self.assertEqual(lookup(db,"et11:family:carn","ru","карнивор","et11:lexeme:13161","et11:sense:13161")["exact_resolution"]["verdict"],"exact_owner_inclusion_documentary_hold")
            owner_scope=lookup(db,"et11:family:nasc","fr","naître","et11:lexeme:7943","et11:sense:7943")["exact_resolution"]
            self.assertEqual(owner_scope["verdict"],"owner_excluded_not_a_derivative")
            self.assertEqual(lookup(db,"et11:family:nasc","fr","naître","et11:lexeme:7943","different")["exact_resolution"]["exact_owner_boundary"],[])
            loc=db.execute("SELECT archive_sha,line,slot FROM extended_article_reading WHERE word=?",("Entzündungsaktivität",)).fetchone()
            r=lookup(db,"et11:family:ag","de","Entzündungsaktivität",source=loc)["exact_resolution"]
            self.assertEqual(r["verdict"],"confirmed_documentary_current_correspondence")
            self.assertFalse(r["stable_registry_id_assigned"])
            self.assertEqual(lookup(db,"et11:family:ag","de","not the lemma",source=loc)["exact_resolution"]["additional_research"],[])
            a=lookup(db,"et11:family:fac","de","purifizieren","et11:lexeme:1245","et11:sense:1245")["exact_resolution"]
            self.assertEqual(a["scoped_evidence"][0]["frequency_state"],"frequency_hold")
if __name__=="__main__":
    unittest.main()

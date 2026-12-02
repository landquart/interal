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
    @unittest.skipUnless(os.environ.get("INTERAL_EVIDENCE_SQLITE"),"full locked data verified with explicit artifact")
    def test_actual_scope_controls(self):
        with sqlite3.connect(Path(os.environ["INTERAL_EVIDENCE_SQLITE"]).resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
            self.assertEqual(db.execute("pragma integrity_check").fetchone(),("ok",))
            self.assertIsNone(db.execute("pragma foreign_key_check").fetchone())
            self.assertEqual(lookup(db,"et11:family:vest","fr","transvestite","et11:lexeme:12948","et11:sense:12948")["exact_resolution"]["verdict"],"exact_owner_exclusion")
            self.assertEqual(lookup(db,"et11:family:carn","ru","карнивор","et11:lexeme:13161","et11:sense:13161")["exact_resolution"]["verdict"],"exact_owner_inclusion_documentary_hold")
            a=lookup(db,"et11:family:fac","de","purifizieren","et11:lexeme:1245","et11:sense:1245")["exact_resolution"]
            self.assertEqual(a["scoped_evidence"][0]["frequency_state"],"frequency_hold")
if __name__=="__main__":
    unittest.main()

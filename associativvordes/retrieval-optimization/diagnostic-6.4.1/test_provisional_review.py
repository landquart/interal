import json
import sqlite3
import unittest
from collections import Counter
from pathlib import Path
from exact_archive import scope
from lookup import FamilyLookup
from provisional_review import CONFIRMED_COUNTS, PUBLISHED_REVIEW_PIN
from retrieval import digest

class ProvisionalReviewTest(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for t in ("chain","glemm"):
            self.db.execute(f"ATTACH DATABASE ':memory:' AS {t}")
        for t in ("proposal","owner_proposal","chain.delta","glemm.delta"):
            self.db.execute(f"CREATE TABLE {t}(query,language,word)")
        self.file=Path(__file__).parent/"provisional-documentary-review.json"
        self.data=json.loads(self.file.read_text())["entries"]

    def test_exact_census_and_no_model_frequency_promotion(self):
        self.assertEqual(digest(self.file),PUBLISHED_REVIEW_PIN)
        self.assertEqual(dict(Counter(r["classification"] for r in self.data)),CONFIRMED_COUNTS)
        self.assertEqual(len({scope(r) for r in self.data}),45)
        for r in self.data:
            self.assertIsNone(r["sense_specific_ipm"])
            self.assertFalse(r["independent_gold"])
            self.assertFalse(r["canonical_membership_changed"])
            self.assertFalse(r["model_or_representative_changed"])
            if r["classification"]=="documentary_supported_frequency_hold":self.assertFalse(r["positive_exact_spelling_ipm"])

    def test_exact_lookup_and_exclusion_precedence(self):
        for r in self.data:
            k=scope(r);other=(*k[:-1],k[-1]+"-wrong")
            f=FamilyLookup(self.db,[],[],documentary_review={k:r})
            got=f.lookup(*k)["scope_resolution"]
            self.assertEqual(got["status"],"unresolved")
            self.assertEqual(got["documentary_review"],r)
            self.assertIsNone(f.lookup(*other)["scope_resolution"]["documentary_review"])
            self.assertNotIn("scope_resolution",f.lookup(*k[:4]))
            ex={**r,"decision_id":"new","status":"excluded"}
            rejected=FamilyLookup(self.db,[],[],decisions=[ex],documentary_review={k:r})
            self.assertIsNone(rejected.lookup(*k)["scope_resolution"]["documentary_review"])

    def test_owner_dispositions_only_for_exact_open_readings(self):
        from owner_exact_reading import load_owner_exact_readings
        review = {scope(r): r for r in self.data}
        decisions = load_owner_exact_readings(self.file.with_name("owner-exact-reading-decisions.json"), review)
        base = FamilyLookup(self.db, [], [], documentary_review=review)
        layered = FamilyLookup(self.db, [], [], documentary_review=review, owner_exact_readings=decisions)
        self.assertEqual({r["outcome"] for r in decisions.values()}, {
            "owner_rejected", "not_accepted_condition_not_verified", "owner_accepted_not_independently_verified"
        })
        for k in review:
            q, f, l, w, x, s = k
            for key in (k, (q,f,l,w,x,s+"-other"), (q,f,l,w,x+"-other",s),
                        (q,f,l,w.upper(),x,s), (q,f,"other",w,x,s),
                        ("et11:element:other","et11:family:other",l,w,x,s)):
                original = base.lookup(*key)
                updated = layered.lookup(*key)
                value = updated["scope_resolution"].pop("owner_exact_reading")
                self.assertEqual(value, decisions.get(key))
                self.assertEqual(original, updated)
            self.assertEqual(base.lookup(*k[:4]), layered.lookup(*k[:4]))
        k, row = next(iter(decisions.items()))
        ex = {**row, "decision_id":"new", "status":"excluded"}
        rejected = FamilyLookup(self.db, [], [], decisions=[ex], owner_exact_readings=decisions)
        result = rejected.lookup(*k)["scope_resolution"]
        self.assertEqual(result["status"], "owner_excluded")
        self.assertIsNone(result["owner_exact_reading"])

    def test_owner_ledger_cannot_bind_to_wrong_archive(self):
        from owner_exact_reading import load_owner_exact_readings
        review = {scope(r): r for r in self.data}
        k = next(k for k, r in review.items() if r["classification"] == "exact_reading_open")
        review[k] = {**review[k], "id": "et11:membership:not-the-same"}
        with self.assertRaises(ValueError):
            load_owner_exact_readings(self.file.with_name("owner-exact-reading-decisions.json"), review)

    def test_explicit_prose_paths_are_guarded_and_spelling_only(self):
        from explicit_prose_overlay import load_explicit_prose
        from explicit_prose_routes import links
        self.assertEqual(list(links("de","Aktivist","Ableitung von aktiv mit dem Ableitungsmorphem",[
            ["aktiv","aktiv"]]))[0][1], ("de","aktiv"))
        self.assertEqual(list(links("ru","археологический","От сущ. археология, далее от другого",[
            ["археология","археология"]]))[0][2]["cited_base_pos"],"noun")
        self.assertFalse(list(links("de","Wort","Ableitung von aktiv mit dem Suffix",[
            ["aktiv","aktiv#Französisch"]])))
        self.assertFalse(list(links("ru","стриктура","Происходит от лат. strictura «сжатие».",[
            ["сжатие","сжатие"]])))
        routes=load_explicit_prose(self.file.parent/"explicit-prose-results")
        f=FamilyLookup(self.db,[],[],explicit_prose=routes)
        base=FamilyLookup(self.db,[],[])
        key=("et11:element:ag","et11:family:ag","de","Interaktivität","x","y")
        result=f.lookup(*key)
        paths=result.pop("explicit_prose_spelling_candidates")
        self.assertEqual(result,base.lookup(*key))
        self.assertEqual(len(paths),1)
        self.assertEqual(paths[0]["method"],"native_derivation_2hop")
        self.assertEqual(paths[0]["via"]["word"],"interaktiv")
        self.assertEqual(paths[0]["via"]["anchor"],["de","aktiv"])
        self.assertFalse(f.lookup(*key[:3],"interaktivität")["explicit_prose_spelling_candidates"])
        self.assertFalse(any(r["method"]=="historical_direct" for hits in routes.values() for r in hits))

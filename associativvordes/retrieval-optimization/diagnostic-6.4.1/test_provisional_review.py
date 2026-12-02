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

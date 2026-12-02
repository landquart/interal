import gzip
import json
from pathlib import Path
import sqlite3
import unittest

from audit import identity
from lookup import FamilyLookup
from retrieval import digest
from targeted import relevant_articles


ROOT = Path(__file__).parent


class LookupTests(unittest.TestCase):
    def test_scoped_identities_are_not_inferred_from_candidate_spellings(self):
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS chain")
        db.execute("ATTACH ':memory:' AS glemm")
        for table in ("proposal", "owner_proposal", "chain.delta", "glemm.delta"):
            db.execute(f"CREATE TABLE {table}(query, language, word)")
        db.execute("INSERT INTO proposal VALUES ('query', 'en', 'word')")
        scope = {"family": "family", "language": "en", "word": "word",
                 "lexeme_id": "lexeme", "sense_id": "sense"}
        candidate = {"query": "other", "language": "en", "word": "word",
                     "status": "candidate_only"}
        lookup = FamilyLookup(db, [scope], [candidate])
        exact = lookup.lookup("query", "family", "en", "word")
        self.assertTrue(exact["legacy_spelling_candidate"])
        self.assertEqual(exact["existing_confirmed_scopes"], [scope])
        other = lookup.lookup("other", "different", "en", "word")
        self.assertEqual(other["existing_confirmed_scopes"], [])
        self.assertEqual(other["additional_spelling_candidate"], candidate)
        self.assertEqual(lookup.lookup("query", "family", "en", "Word")["existing_confirmed_scopes"], [])
        db.close()


class DictionaryEvidence(unittest.TestCase):
    def test_article_gloss_and_typed_family_are_independent_constraints(self):
        article = {
            "pos": "noun", "glosses": ["Exact  Reading"], "line": 23,
            "templates": [("other", 16, 1, "bor", "la", "lemma")],
        }
        example = {"query": "family"}
        evidence, = relevant_articles(example, [article], "noun", "exact reading")
        self.assertTrue(evidence["exact_reading"])
        self.assertEqual(evidence["historical_anchor_matches"], [])
        other, = relevant_articles({"query": "other"}, [article], "adj", "Exact reading")
        self.assertFalse(other["exact_reading"])
        self.assertEqual(other["historical_anchor_matches"], [[16, 1, "bor", "la", "lemma"]])


class DiagnosticArtifacts(unittest.TestCase):
    def test_published_registry_and_provenance(self):
        receipt = json.loads((ROOT / "receipt.json").read_text())
        self.assertEqual(receipt["baseline_hits"] + receipt["baseline_misses"], receipt["development"])
        rows = []
        for path, pin in receipt["output_pins"].items():
            file = ROOT / path
            self.assertEqual(digest(file), pin)
            if path.startswith("registry/"):
                with gzip.open(file, "rt", encoding="utf-8") as stream:
                    rows.extend(map(json.loads, stream))
        self.assertEqual(len(rows), receipt["baseline_misses"])
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        self.assertTrue(all(row["cause"] and row["evidence"]["archive_ids"] for row in rows))
        confirmed = {
            identity(row): row["decision_id"]
            for row in map(json.loads, (ROOT / "confirmed-routes.jsonl").read_text().splitlines())
        }
        for row in rows:
            if row["state"] == "routed_existing_scope":
                self.assertEqual(confirmed[identity(row)], row["owner_decision_id"])
            if row["state"] == "owner_excluded":
                self.assertNotIn(identity(row), confirmed)
        candidates = ROOT / "native-candidates.jsonl.gz"
        self.assertEqual(digest(candidates), receipt["candidate_archive_sha256"])
        with gzip.open(candidates, "rt", encoding="utf-8") as stream:
            output = list(map(json.loads, stream))
        self.assertEqual(len(output), receipt["experiments"]["native_linked_historical_anchors"]["new_spelling_pairs"])
        self.assertTrue(all(row["status"] == "candidate_only" and row["native_edges"] for row in output))
        self.assertEqual(len({(r["query"], r["language"], r["word"]) for r in output}), len(output))
        self.assertFalse(receipt["independent_test_used"])
        self.assertFalse(receipt["production_changed"])
        self.assertEqual(receipt["new_memberships"], 0)
        capture = ROOT / "supplementary-dictionary-capture.jsonl.gz"
        self.assertEqual(digest(capture), receipt["inputs"]["new_dictionary"])
        with gzip.open(capture, "rt", encoding="utf-8") as stream:
            captured = list(map(json.loads, stream))
        self.assertEqual(len(captured), sum(receipt["supplementary_dictionary"]["source_records"]["new"].values()))
        self.assertEqual(len(captured), len({(x["edition"], x["language"], x["word"]) for x in captured}))


if __name__ == "__main__":
    unittest.main()

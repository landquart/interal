import csv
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
        path = {"query": "other", "language": "en", "word": "word", "edges": []}
        lookup = FamilyLookup(db, [scope], [candidate], {("other", "en", "word"): path})
        exact = lookup.lookup("query", "family", "en", "word")
        self.assertTrue(exact["legacy_spelling_candidate"])
        self.assertEqual(exact["existing_confirmed_scopes"], [scope])
        other = lookup.lookup("other", "different", "en", "word")
        self.assertEqual(other["existing_confirmed_scopes"], [])
        self.assertEqual(other["additional_spelling_candidate"], candidate)
        self.assertEqual(other["dictionary_edition_spelling_candidate"], path)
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


class CompleteEditionTests(unittest.TestCase):
    def test_typed_templates_keep_written_operand_and_skip_ambiguity(self):
        from typed_paths import operands

        self.assertEqual(list(operands(
            {"name": "ety", "args": {"1": "it", "2": ":bor", "3": "la:āctus"}}, "it", False
        )), [("ety:bor", "la", "āctus")])
        self.assertEqual(list(operands(
            {"name": "suffix", "args": {"1": "it", "2": "attuale", "3": "mente"}}, "it", True
        )), [("suffix", "it", "attuale")])
        self.assertFalse(list(operands(
            {"name": "ety", "args": {"1": "it", "2": ":cog", "3": "la:āctus"}}, "it", True
        )))

    def test_published_edition_paths_and_scopes_preserve_authority(self):
        from reconcile_edition import key, read_rows
        from retrieval import digest
        from collections import Counter

        root = Path(__file__).parent
        receipt = json.loads((root / "edition-ledger" / "receipt.json").read_text())
        states = Counter()
        novel_scope_ids = set()
        for language, metrics in receipt["languages"].items():
            ledger = root / "edition-ledger" / f"{language}.jsonl.gz"
            paths = root / "edition-candidates" / f"{language}.jsonl.gz"
            self.assertEqual(digest(ledger), metrics["ledger_sha256"])
            self.assertEqual(digest(paths), metrics["candidates_sha256"])
            pairs = {key(row): row for row in read_rows(paths)}
            self.assertEqual(len(pairs), metrics["new_pairs"])
            for scope in read_rows(ledger):
                self.assertEqual(scope["language"], language)
                states[scope["previous_state"]] += 1
                path = scope["typed_path"]
                if not path:
                    continue
                self.assertEqual(path, pairs[key(scope)])
                terminal = path["edges"][-1]
                self.assertEqual(terminal["target"], [scope["language"], scope["word"]])
                self.assertIn(terminal["sha256"], {a["sha256"] for a in scope["article_locators"]})
                if scope["previous_state"] == "owner_excluded":
                    self.assertEqual(scope["diagnostic"], "archived_exclusion")
                if scope["previous_state"] == "unresolved":
                    novel_scope_ids.add(scope["id"])
        self.assertEqual(sum(states.values()), receipt["total_scopes"])
        self.assertEqual(len(novel_scope_ids), 26)
        with (root / "full-edition-review.tsv").open(encoding="utf-8") as file:
            reviewed = {f"et11:membership:{r['scope']}" for r in csv.DictReader(file, delimiter="\t")}
        self.assertEqual(reviewed, novel_scope_ids)
        selected = list(read_rows(root / "reviewed-scope-evidence.jsonl"))
        self.assertEqual(len({r["id"] for r in selected}), states["candidate_only"])
        self.assertTrue(all(r["source"]["sense_slots"] for r in selected))


class ArchiveReconciliationTests(unittest.TestCase):
    def test_exact_identity_requires_documented_family_alias(self):
        from reconcile_archives import match_fields

        scope = {"family": "et11:family:reg", "language": "it", "word": "rettore",
                 "pos": "noun", "gloss": "chi dirige"}
        record = {"id": "10007", "family": "rect", "language": "it", "word": "rettore",
                  "pos": "noun", "sense": "chi dirige", "formal_chain": "rector → rettore",
                  "sources": "documented article", "current_status": "confirmed"}
        self.assertEqual(match_fields(scope, record, "10007", ["rect"]), ([], False))
        self.assertEqual(match_fields(scope, record, "10007", [])[0], ["family"])
        self.assertEqual(match_fields(scope, dict(record, sense="another sense"), "10007",
                                      ["rect"])[0], ["gloss"])

    def test_complete_reconciliation_preserves_scope_and_priority(self):
        from collections import Counter
        from reconcile_edition import read_rows

        directory = ROOT / "archive-ledger"
        receipt = json.loads((directory / "receipt.json").read_text())
        data = directory / "routes.jsonl.gz"
        self.assertEqual(digest(data), receipt["route_pin"])
        restored = {row["id"]: row for row in read_rows(data)}
        old = {row["id"]: row for p in (ROOT / "registry").glob("*.jsonl.gz") for row in read_rows(p)}
        self.assertEqual(restored.keys(), old.keys())
        self.assertEqual(len(restored), 800)
        fields = ("family", "language", "word", "lexeme_id", "sense_id", "query")
        for key, row in restored.items():
            self.assertEqual([row[k] for k in fields], [old[key][k] for k in fields])
            if old[key]["state"] == "owner_excluded":
                self.assertEqual(row["status"], "later_exclusion")
            if old[key]["state"] == "routed_existing_scope":
                self.assertEqual(row["status"], "existing_owner_route")
            if row["status"] == "later_exclusion":
                self.assertTrue(row["decision_ids"])
        self.assertEqual(dict(Counter(x["status"] for x in restored.values())), receipt["counts"])
        self.assertEqual(restored["et11:membership:1245"]["status"], "frequency_only_hold")
        self.assertEqual(restored["et11:membership:3212"]["status"], "later_exclusion")
        self.assertEqual(restored["et11:membership:13054"]["status"], "stage11_provisional_evidence")
        self.assertEqual(restored["et11:membership:10007"]["status"], "stage02_archived_confirmation")
        self.assertTrue(receipt["reconciliation_complete"])
        self.assertEqual(receipt["new_scientific_labels"], 0)

    def test_archive_lookup_does_not_infer_membership(self):
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS chain")
        db.execute("ATTACH ':memory:' AS glemm")
        for table in ("proposal", "owner_proposal", "chain.delta", "glemm.delta"):
            db.execute(f"CREATE TABLE {table}(query, language, word)")
        scoped = {"query": "q", "family": "f", "language": "en", "word": "word",
                  "sense_id": "rejected-sense", "status": "later_exclusion"}
        index = FamilyLookup(db, [], [], archived=[scoped])
        exact = index.lookup("q", "f", "en", "word")
        self.assertEqual(exact["reconciled_archival_scopes"], [scoped])
        self.assertEqual(exact["existing_confirmed_scopes"], [])
        self.assertFalse(exact["legacy_spelling_candidate"])
        self.assertEqual(index.lookup("another", "f", "en", "word")["reconciled_archival_scopes"], [])
        db.close()


class ScopedDecisionTests(unittest.TestCase):
    def test_baseline_hit_cannot_override_owner_exclusion_or_transfer_it(self):
        from lookup import owner_scope_decisions
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS chain")
        db.execute("ATTACH ':memory:' AS glemm")
        for table in ("proposal", "owner_proposal", "chain.delta", "glemm.delta"):
            db.execute(f"CREATE TABLE {table}(query, language, word)")
        db.execute("INSERT INTO proposal VALUES ('et11:element:da', 'fr', 'donation')")
        db.execute("CREATE TABLE owner_entry(id, language, word, lexeme_id, sense_id)")
        db.execute("CREATE TABLE owner_decision(id, entry_id, family_id, status)")
        db.execute("INSERT INTO owner_entry VALUES ('e', 'fr', 'donation', 'l', 's')")
        db.execute("INSERT INTO owner_decision VALUES ('d', 'e', 'et11:family:da', 'excluded')")
        db.execute("INSERT INTO owner_decision VALUES ('d2', 'e', 'et11:family:don', 'eligible')")
        archived = dict(query="et11:element:da", family="et11:family:da", language="fr",
                        word="donation", lexeme_id="l", sense_id="s",
                        status="stage02_archived_confirmation")
        lookup = FamilyLookup(db, [], [], archived=[archived], decisions=owner_scope_decisions(db))
        exact = lookup.lookup("et11:element:da", "et11:family:da", "fr", "donation", "l", "s")
        self.assertTrue(exact["legacy_spelling_candidate"])
        self.assertEqual(exact["scope_resolution"]["status"], "owner_excluded")
        other = lookup.lookup("et11:element:da", "et11:family:da", "fr", "donation", "l", "other")
        self.assertEqual(other["scope_resolution"]["status"], "unresolved")
        transferred = lookup.lookup("et11:element:don", "et11:family:don", "fr", "donation", "l", "s")
        self.assertEqual(transferred["scope_resolution"]["status"], "owner_eligible")
        with self.assertRaises(ValueError):
            lookup.lookup("et11:element:da", "et11:family:don", "fr", "donation", "l", "s")
        with self.assertRaises(ValueError):
            lookup.lookup("et11:element:da", "et11:family:da", "fr", "donation", "l")
        db.close()

    def test_archive_status_is_not_promoted_to_current_owner_authority(self):
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS chain")
        db.execute("ATTACH ':memory:' AS glemm")
        for table in ("proposal", "owner_proposal", "chain.delta", "glemm.delta"):
            db.execute(f"CREATE TABLE {table}(query, language, word)")
        for status in ("stage02_archived_confirmation", "stage11_provisional_evidence", "frequency_only_hold"):
            row = dict(query="q", family="f", language="it", word="word",
                       lexeme_id="l", sense_id="s", status=status)
            result = FamilyLookup(db, [], [], archived=[row]).lookup("q", "f", "it", "word", "l", "s")
            self.assertEqual(result["scope_resolution"]["status"], status)
            self.assertEqual(result["existing_confirmed_scopes"], [])
        db.close()


if __name__ == "__main__":
    unittest.main()

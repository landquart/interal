"""Verify the development packet and its lossless review handoff."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest

from load_stage643_reviewed_model_batches import APPROVED
from stage643_historical_replay_locks import EDITIONS

WORK = Path(__file__).parent
PREFIX = "stage643-national-ende-ru-"
LANGUAGES = {"en", "de", "ru"}
BLOCKER = "earliest_model_documentation_needed"


def data(name):
    return json.loads((WORK / name).read_bytes())


def rows(name, checksum):
    contents = gzip.decompress((WORK / f"{PREFIX}{name}.jsonl.gz").read_bytes())
    if sha256(contents).hexdigest() != checksum:
        raise ValueError(f"{name} checksum changed")
    return list(map(json.loads, contents.splitlines()))


class NationalEndeRuTest(unittest.TestCase):
    def setUp(self):
        self.report = data(PREFIX + "receipt.json")

    def test_packets_match_scopes_and_locks(self):
        seen = set()
        for name, pin in self.report["new_packets"].items():
            raw = (WORK / name).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), pin)
            packet = json.loads(raw)
            scopes = {r["scope"] for r in packet["records"]}
            self.assertEqual(len(scopes), packet["bindings"])
            self.assertEqual(scopes, APPROVED[pin])
            self.assertFalse(seen & scopes)
            self.assertFalse(any(packet[f] for f in (
                "membership_changed", "frequency_changed", "production_changed",
                "global_representative_certified", "applied_to_experimental_registry")))
            for r in packet["records"]:
                self.assertIn(r["language"], LANGUAGES)
                self.assertTrue(r["development_only"])
                self.assertIsNone(r["frequency_F"])
                self.assertGreaterEqual(len(r["reviewed_chain"]), 2)
                self.assertTrue(r["source"]["literal_or_reviewed_sense_slots"])
                locator = r["source"]["dictionary"]
                self.assertEqual(locator["source_sha256"], EDITIONS[locator["edition"]][0])
                self.assertEqual(r["source"]["national_model_owner"], r["language"])
            seen.update(scopes)
        for name, provenance in self.report["integrated_packets"].items():
            raw = (WORK / name).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), provenance["sha256"])
            earlier = {r["scope"] for r in json.loads(raw)["records"]}
            self.assertEqual(len(earlier), provenance["scopes_already_removed"])
            self.assertFalse(earlier & seen)
        self.assertEqual(len(seen), self.report["new_model_bindings"])

    def test_handoff_partitions_latest_pending_work_by_scope(self):
        outputs = self.report["outputs"]
        sent = rows("working-model-handoff", outputs["working-model-handoff"])
        open_rows = rows("remaining-model-scopes", outputs["remaining-model-scopes"])
        sent_ids = {r["scope"] for r in sent}
        open_ids = {r["scope"] for r in open_rows}
        self.assertEqual(len(sent_ids), len(sent))
        self.assertEqual(len(open_ids), len(open_rows))
        self.assertFalse(sent_ids & open_ids)
        self.assertEqual(len(sent) + len(open_rows), self.report["all_residual_records_reconciled_once"])
        self.assertTrue(all(r["for_streams"] == [5, 6] and not r["final_representative_certified"]
                            for r in sent))
        self.assertTrue(all(r["current_model"] is None for r in open_rows))
        for l, numbers in self.report["languages"].items():
            self.assertEqual(numbers["formation_scopes_after"],
                             sum(r["language"] == l for r in open_rows))
            delta = numbers["formation_scopes_before"] - numbers["formation_scopes_after"]
            self.assertEqual(delta, sum(r["language"] == l for r in sent))
            self.assertLessEqual(numbers["formation_groups_after"], numbers["formation_groups_before"])
        self.assertEqual(self.report["german_original"]["source_sha256"], EDITIONS["de"][0])

    def test_priority_comparisons_keep_unresolved_rivals(self):
        r = self.report
        outcomes = rows("priority-rival-recheck", r["outputs"]["priority-rival-recheck"])
        self.assertEqual(len(outcomes), r["priority_single_rival_initial_comparisons"])
        self.assertEqual(sum(a["proven_different_model"] for a in outcomes),
                         r["priority_rivals_demonstrated_separate_model"])
        self.assertEqual(sum(a["same_pair_still_single_rival"] for a in outcomes),
                         r["priority_rivals_comparisons_retained"])
        self.assertTrue(all(not a["same_pair_still_single_rival"] for a in outcomes
                            if a["proven_different_model"]))
        self.assertLess(r["model_replay"]["first_blocker_counts"][BLOCKER],
                        r["baseline_model_replay"]["first_blocker_counts"][BLOCKER])

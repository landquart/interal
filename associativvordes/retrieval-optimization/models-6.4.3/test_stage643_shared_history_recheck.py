"""Protect the published shared-history handoff and earlier model re-use."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest

from load_stage643_reviewed_model_batches import APPROVED

HERE = Path(__file__).resolve().parent
DATA = HERE / "historical-recheck"


class SharedHistoryRecheckTest(unittest.TestCase):
    def test_artifacts_match_receipt(self):
        receipt = json.loads((DATA / "receipt.json").read_bytes())
        artifacts = {}
        for name, digest in receipt["outputs"].items():
            data = gzip.decompress((DATA / f"{name}.jsonl.gz").read_bytes())
            self.assertEqual(sha256(data).hexdigest(), digest, name)
            artifacts[name] = list(map(json.loads, data.splitlines()))

        old = artifacts["wave10-reconstructed-comparisons"]
        self.assertEqual(len(old), 35)
        outside = [row for row in old if row["proof_needed"] == "outside_pending_lanes"]
        self.assertEqual(len(outside), 8)
        self.assertTrue(all(row["rival_is_bound_to_different_model"]
                            and not row["still_same_single_rival_comparison"] for row in outside))
        routes = artifacts["historical-route-handoff"]
        self.assertEqual(len({tuple(row["route"]) for row in routes}), len(routes))
        self.assertEqual(sum(len(row["recipient_scopes"]) for row in routes) - len(routes),
                         receipt["duplicate_scope_route_lookups_avoided"])
        shared = {tuple(row["route"]): set(row["recipient_scopes"]) for row in routes
                  if len(row["recipient_languages"]) > 1}
        handoff = artifacts["historical-owner-review-handoff"]
        self.assertEqual({row["scope"] for row in handoff}, set().union(*shared.values()))
        self.assertTrue(all(row["scope"] in shared[tuple(row["historical_route"])]
                            and not row["national_model_assigned"] for row in handoff))

    def test_priority_models_keep_archive_and_frequency_authority(self):
        raw = (HERE / "stage643-shared-history-priority-models.json").read_bytes()
        packet = json.loads(raw)
        rows = packet["records"]
        self.assertEqual(len(rows), packet["bindings"])
        self.assertEqual({row["scope"] for row in rows}, APPROVED[sha256(raw).hexdigest()])
        self.assertFalse(any(packet[key] for key in ("production_changed", "membership_changed",
                                                     "frequency_changed", "global_representative_certified")))
        for row in rows:
            self.assertTrue(row["development_only"])
            self.assertIsNone(row["frequency_F"])
            self.assertTrue(row["source"]["reviewed_chain"])
            self.assertTrue(row["source"]["article_references"])

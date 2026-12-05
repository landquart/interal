"""Protect the published shared-history handoff and earlier model re-use."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest

from load_stage643_reviewed_model_batches import APPROVED
from load_stage643_reviewed_frequency_batches import load_frequency_batches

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

    def test_round18_final_audit_preserves_the_ten_exact_scopes(self):
        final = json.loads((HERE / "stage643-shared-history-final-evidence.json").read_bytes())
        handoff = {}
        with gzip.open(DATA / "historical-owner-review-handoff.jsonl.gz", "rt") as source:
            for row in map(json.loads, source):
                handoff[row["scope"]] = row
        cohort = final["historical_shared_route_cohort"]
        self.assertEqual(cohort["total_in_round18_chat"],
                         cohort["uniquely_model_resolved_in_round18_chat"] + len(final["branches"]))
        self.assertEqual(cohort["unique_model_resolutions_added"], 0)
        self.assertEqual(final["registry_mutations"], 0)
        seen = set()
        for branch in final["branches"]:
            self.assertTrue(branch["new_evidence"])
            for row in branch["recipient_links"]:
                scope = row["scope"]
                self.assertNotIn(scope, seen)
                seen.add(scope)
                reference = handoff[scope]
                self.assertEqual(reference["historical_route"], branch["historical_route"])
                for key in ("language", "lexeme", "sense", "archive_group", "national_review_stream"):
                    self.assertEqual(row[key], reference[key])
                self.assertEqual(row["national_model_status"], "open")
                self.assertTrue(row["recipient_source_locators"])
                self.assertTrue(all(source["sense_slots"] for source in row["recipient_source_locators"]))
        self.assertEqual(seen, set(handoff))
        participle = next(row for row in final["branches"] if row["historical_route"] == ["la", "stringens"])
        self.assertEqual(participle["historical_decision"], "documented_participial_inflection")
        self.assertEqual(participle["ruled_out_on_this_route"], "independent_latin_ent_suffix")

    def test_thll_adjudication_reuses_exact_recipient_scopes(self):
        raw = (HERE / "stage643-shared-history-thll-models.json").read_bytes()
        packet = json.loads(raw)
        receipt = json.loads((HERE / "stage643-shared-history-thll-receipt.json").read_bytes())
        self.assertEqual(receipt["model_packet_sha256"], sha256(raw).hexdigest())
        bindings = {r["scope"]: r for r in packet["records"]}
        self.assertEqual(len(bindings), packet["bindings"])
        self.assertEqual(set(bindings), APPROVED[sha256(raw).hexdigest()])
        expected = json.loads((HERE / "stage643-shared-history-final-evidence.json").read_bytes())
        historical_scopes = {
            tuple(route["historical_route"]): {r["scope"] for r in route["recipient_links"]}
            for route in expected["branches"]
        }
        for route in receipt["routes"]:
            scopes = {r["scope"] for r in route["recipient_links"]}
            self.assertEqual(scopes, historical_scopes[tuple(route["historical_route"])])
            if route["disposition"] == "working_formation_replayed":
                self.assertEqual(scopes, set(bindings))
                for row in route["recipient_links"]:
                    binding = bindings[row["scope"]]
                    self.assertEqual(row["working_model"], binding["documented_model"])
                    self.assertEqual(binding["documented_first_component"], "-ītus")
                    self.assertIsNone(binding["frequency_F"])
            else:
                self.assertTrue(all(r["working_model"] is None for r in route["recipient_links"]))
        census = receipt["route_census"]
        self.assertEqual(census["cohort"], census["working_model_routes"]
                         + census["independent_latin_derivation_ruled_out_on_route"]
                         + census["formation_order_still_open"])
        self.assertEqual(receipt["model_replay"]["global_representatives_certified"], 0)

    def test_closeout_frequency_packets_and_owner_handoff(self):
        receipt = json.loads((HERE / "stage643-shared-history-closeout-receipt.json").read_bytes())
        cap_by_scope = {
            row["scope"]: row["F"][1]
            for i in receipt["owner_handoff"] for row in i["reviewed_recipient_scopes"]
            if row["F"] is not None
        }
        model_bindings = {}
        frequency_packets = []
        for name, pin in receipt["packet_sha256"].items():
            path = HERE / name
            raw = path.read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), pin)
            packet = json.loads(raw)
            if "records" in packet:
                self.assertEqual({row["scope"] for row in packet["records"]}, APPROVED[pin])
                model_bindings.update({
                    row["scope"]: {
                        **row, "spelling_upper_F": cap_by_scope.get(row["scope"], 100)
                    } for row in packet["records"]
                })
            else:
                frequency_packets.append(path)
        intervals = load_frequency_batches(frequency_packets, model_bindings, set())
        self.assertEqual(set(intervals), set(cap_by_scope))
        self.assertEqual(len(intervals), receipt["new_frequency_allocations"])
        self.assertEqual(len(receipt["archive_transitions"]), 6)
        working = [r for r in receipt["owner_handoff"] if r["working_representative"]]
        self.assertEqual({r["working_representative"]["word"] for r in working},
                         {"gratuito", "gratitud", "gratitudine"})
        italian = next(r for r in working if r["working_representative"]["word"] == "gratuito")
        self.assertFalse(italian["current_observed_frontier"]["archive_open"])
        self.assertTrue(all(not r["global_representative_certified"] for r in working))

    def test_closeout_keeps_historical_scope_separate_from_model(self):
        receipt = json.loads((HERE / "stage643-shared-history-closeout-receipt.json").read_bytes())
        intake = receipt["updated_cache_intake"]
        for name, pin in intake["output_sha256"].items():
            data = gzip.decompress((DATA / f"{name}.jsonl.gz").read_bytes())
            self.assertEqual(sha256(data).hexdigest(), pin)
        held = next(r for r in receipt["final_historical_route_reviews"]
                    if r["historical_route"] == ["la", "contemporāneus"])
        self.assertEqual(len(held["component_sequences"]), 2)
        self.assertTrue(all(r["working_model"] is None for r in held["recipient_links"]))
        wave10 = [json.loads(row) for row in gzip.decompress(
            (DATA / "wave10-reconstructed-comparisons.jsonl.gz").read_bytes()).splitlines()]
        self.assertEqual(len(wave10), 35)
        self.assertFalse(any(row["still_same_single_rival_comparison"] for row in wave10))

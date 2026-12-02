"""Replay the three exact-reading annotations against the original 800-case ledger."""
import argparse
import gzip
import json
from pathlib import Path

from exact_archive import read_archive, scope
from lookup import FamilyLookup, owner_scope_decisions
from owner_exact_reading import load_owner_exact_readings
from provisional_review import load_review
from retrieval import check_pin, open_snapshot

HERE = Path(__file__).parent


def run(inputs):
    receipt = json.loads((HERE / "receipt.json").read_text())
    confirmed = HERE / "confirmed-routes.jsonl"
    candidates = HERE / "native-candidates.jsonl.gz"
    check_pin(confirmed, receipt["output_pins"][confirmed.name])
    check_pin(candidates, receipt["candidate_archive_sha256"])
    with open_snapshot(inputs) as db, confirmed.open(encoding="utf-8") as f, \
            gzip.open(candidates, "rt", encoding="utf-8") as n:
        archive = read_archive(HERE / "archive-ledger", db)
        review = load_review(HERE / "provisional-documentary-review.json", db)
        decisions = load_owner_exact_readings(HERE / "owner-exact-reading-decisions.json", review)
        options = dict(archived=archive, decisions=list(owner_scope_decisions(db)), documentary_review=review)
        rows = list(map(json.loads, f))
        experimental = list(map(json.loads, n))
        baseline = FamilyLookup(db, rows, experimental, **options)
        updated = FamilyLookup(db, rows, experimental, owner_exact_readings=decisions, **options)
        observed = set()
        for row in archive:
            exact = scope(row)
            for key, expected in ((exact, decisions.get(exact)), ((*exact[:-1], "audit:wrong-reading"), None)):
                old = baseline.lookup(*key)
                new = updated.lookup(*key)
                got = new["scope_resolution"].pop("owner_exact_reading")
                if old != new or got != expected:
                    raise ValueError(f"{row['id']}: displaced, lost or leaked exact decision")
                if got is not None:
                    observed.add(key)
            if baseline.lookup(*exact[:4]) != updated.lookup(*exact[:4]):
                raise ValueError(f"{row['id']}: unscoped lookup changed")
        if observed != set(decisions) or len(archive) != 800:
            raise ValueError("Unexpected replay coverage")
        return {"scopes_checked": len(archive), "wrong_sense_controls": len(archive),
                "unscoped_controls": len(archive), "owner_annotations_found": len(observed),
                "baseline_unchanged": True, "independent_gold": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().inputs), sort_keys=True))

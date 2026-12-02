"""Read the experimental family lookup at spelling and scoped-identity levels."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path

from retrieval import check_pin, open_snapshot, proposal_present


class FamilyLookup:
    def __init__(self, snapshot, confirmed, candidates):
        self.snapshot = snapshot
        self.confirmed = defaultdict(list)
        for row in confirmed:
            key = row["family"], row["language"], row["word"]
            self.confirmed[key].append(row)
        self.candidates = {}
        for row in candidates:
            key = row["query"], row["language"], row["word"]
            if row["status"] != "candidate_only" or key in self.candidates:
                raise ValueError(f"Unexpected candidate identity: {key}")
            self.candidates[key] = row

    def lookup(self, query, family, language, word):
        spelling = (query, language, word)
        return {
            "legacy_spelling_candidate": proposal_present(self.snapshot, spelling),
            "additional_spelling_candidate": self.candidates.get(spelling),
            "existing_confirmed_scopes": self.confirmed.get((family, language, word), []),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    parser.add_argument("query")
    parser.add_argument("family")
    parser.add_argument("language")
    parser.add_argument("word")
    args = parser.parse_args()
    receipt = json.loads((args.output / "receipt.json").read_text())
    confirmed = args.output / "confirmed-routes.jsonl"
    candidates = args.output / "native-candidates.jsonl.gz"
    check_pin(confirmed, receipt["output_pins"][confirmed.name])
    check_pin(candidates, receipt["candidate_archive_sha256"])
    with open_snapshot(args.inputs) as db, confirmed.open(encoding="utf-8") as authority, \
         gzip.open(candidates, "rt", encoding="utf-8") as experimental:
        index = FamilyLookup(db, map(json.loads, authority), map(json.loads, experimental))
        print(json.dumps(index.lookup(args.query, args.family, args.language, args.word),
                         ensure_ascii=False, indent=2))

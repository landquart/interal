"""Read the experimental family lookup at spelling and scoped-identity levels."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path

from retrieval import check_pin, open_snapshot, proposal_present


class FamilyLookup:
    def __init__(self, snapshot, confirmed, candidates, edition=None, archived=None):
        self.snapshot = snapshot
        self.confirmed = defaultdict(list)
        for row in confirmed:
            key = row["family"], row["language"], row["word"]
            self.confirmed[key].append(row)
        self.candidates = {}
        self.edition = edition
        self.archived = None
        if archived is not None:
            self.archived = defaultdict(list)
            for row in archived:
                self.archived[row["query"], row["family"], row["language"], row["word"]].append(row)
        for row in candidates:
            key = row["query"], row["language"], row["word"]
            if row["status"] != "candidate_only" or key in self.candidates:
                raise ValueError(f"Unexpected candidate identity: {key}")
            self.candidates[key] = row

    def lookup(self, query, family, language, word):
        spelling = (query, language, word)
        result = {
            "legacy_spelling_candidate": proposal_present(self.snapshot, spelling),
            "additional_spelling_candidate": self.candidates.get(spelling),
            "existing_confirmed_scopes": self.confirmed.get((family, language, word), []),
        }
        if self.edition is not None:
            result["dictionary_edition_spelling_candidate"] = self.edition.get(spelling)
        if self.archived is not None:
            result["reconciled_archival_scopes"] = self.archived.get((query, family, language, word), [])
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    parser.add_argument("--full-edition", action="store_true")
    parser.add_argument("--reconciled-archives", action="store_true")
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
    edition = None
    if args.full_edition:
        edition_receipt = json.loads((args.output / "edition-ledger" / "receipt.json").read_text())
        metadata = edition_receipt["languages"][args.language]
        source = args.output / "edition-candidates" / f"{args.language}.jsonl.gz"
        check_pin(source, metadata["candidates_sha256"])
        with gzip.open(source, "rt", encoding="utf-8") as file:
            edition = {(r["query"], r["language"], r["word"]): r for r in map(json.loads, file)}
    archived = None
    if args.reconciled_archives:
        archive_dir = args.output / "archive-ledger"
        archive_metadata = json.loads((archive_dir / "receipt.json").read_text())
        archive_routes = archive_dir / "routes.jsonl.gz"
        check_pin(archive_routes, archive_metadata["route_pin"])
        with gzip.open(archive_routes, "rt", encoding="utf-8") as file:
            archived = list(map(json.loads, file))
    with open_snapshot(args.inputs) as db, confirmed.open(encoding="utf-8") as authority, \
         gzip.open(candidates, "rt", encoding="utf-8") as experimental:
        index = FamilyLookup(db, map(json.loads, authority), map(json.loads, experimental), edition, archived)
        print(json.dumps(index.lookup(args.query, args.family, args.language, args.word),
                         ensure_ascii=False, indent=2))

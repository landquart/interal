"""Bind reviewed etymologies to exact archived identities and source article slots."""

import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path

from audit import write_jsonl
from reconcile_edition import read_rows
from targeted import BASE_PIN, dictionary_records


def bind(previous, capture, notes):
    registry = {}
    for path in sorted((previous / "registry").glob("*.jsonl.gz")):
        registry.update({row["id"]: row for row in read_rows(path) if row["state"] == "candidate_only"})
    records = dictionary_records(capture, BASE_PIN)
    articles = defaultdict(list)
    for record in records:
        if record["status"] == "captured":
            for witness in record["articles"]:
                key = (record["edition"], record["language"], record["word"], witness["line"])
                articles[key].append((record, witness))
    output = []
    with notes.open(encoding="utf-8", newline="") as stream:
        for note in csv.DictReader(stream, delimiter="\t"):
            scope_id = f"et11:membership:{note['scope']}"
            scope = registry.pop(scope_id)
            source = (note["edition"], scope["language"], scope["word"], int(note["line"]))
            (packet, witness), = articles[source]
            article = witness["article"]
            slots = [int(x) for x in note["slots"].split(",")]
            if article["pos"] != scope["pos"] or any(
                not article["senses"][slot].get("glosses") for slot in slots
            ):
                raise ValueError(f"Unbound source reading: {scope_id}")
            output.append({
                **{name: scope[name] for name in ("id", "family", "language", "word", "lexeme_id", "sense_id")},
                **{name: note[name] for name in ("path", "correspondence", "finding", "note")},
                "source": {"url": packet["raw_url"], "edition": packet["edition"],
                           "line": witness["line"], "sha256": witness["raw_sha256"],
                           "sense_slots": slots},
                "independent_reference": note["independent_reference"] or None,
                "review_kind": "development_linguistic_evidence",
            })
    if registry:
        raise ValueError(f"Missing reviewed candidates: {sorted(registry)}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "capture", "notes", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    rows = bind(args.previous, args.capture, args.notes)
    write_jsonl(args.output, rows)
    print(json.dumps({"reviewed": len(rows)}))

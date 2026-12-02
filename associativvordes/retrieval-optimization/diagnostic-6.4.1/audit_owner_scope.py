"""Audit every registered development row against immutable spelling routes and exact owner exclusions."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from lookup import owner_scope_decisions
from retrieval import check_pin, INPUT_PINS, open_snapshot, proposal_present


def audit(inputs):
    check_pin(inputs / "frozen.jsonl.gz", INPUT_PINS["frozen.jsonl.gz"])
    by_language = {}
    excluded = []
    with open_snapshot(inputs) as db:
        decisions = list(owner_scope_decisions(db))
        exclusions = {(r["family"], r["language"], r["word"], r["lexeme_id"], r["sense_id"]): r
                      for r in decisions if r["status"] == "excluded"}
        with gzip.open(inputs / "frozen.jsonl.gz", "rt", encoding="utf-8") as file:
            for r in map(json.loads, file):
                if r.get("split") != "development" or r.get("registered") is not True:
                    continue
                hit = proposal_present(db, (r["query"], r["language"], r["word"]))
                counts = by_language.setdefault(r["language"], Counter())
                counts["registered"] += 1
                counts["spelling_hits"] += int(hit)
                key = tuple(r[k] for k in ("family", "language", "word", "lexeme_id", "sense_id"))
                if key in exclusions:
                    counts["excluded"] += 1
                    counts["excluded_spelling_hits"] += int(hit)
                    excluded.append(dict(id=r["id"], query=r["query"], spelling_hit=hit, **exclusions[key]))
    total = sum(by_language.values(), Counter())
    return {"by_language": by_language, "total": total, "exclusions": sorted(excluded, key=lambda x:x["id"]),
            "scope_exclusions_in_snapshot": len(exclusions), "nonexcluded_archive_rows": total["registered"]-total["excluded"],
            "nonexcluded_spelling_hits": total["spelling_hits"]-total["excluded_spelling_hits"],
            "independent_test_used": False, "scientific_precision": None, "production_changed": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    result = audit(a.inputs)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps(result["total"], ensure_ascii=False))

"""Reconcile complete-edition spelling candidates with the frozen scope ledger."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import time
import unicodedata

from audit import write_jsonl
from edition_paths import LANGUAGES
from retrieval import check_pin, digest, open_snapshot, proposal_present
from targeted import normalized_reading


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        yield from map(json.loads, file)


def key(row):
    return row["query"], row["language"], row["word"]


def collect(archive, scopes, language, manifest):
    grouped = defaultdict(list)
    for scope in scopes:
        grouped[scope["word"]].append(scope)
    hits = defaultdict(list)
    with gzip.open(archive, "rb") as stream:
        for index, raw in enumerate(stream, 1):
            article = json.loads(raw)
            if article.get("lang_code") != language:
                raise ValueError(f"{archive}:{index}: unexpected language")
            word = unicodedata.normalize("NFC", article["word"])
            matching = grouped.get(word)
            if not matching:
                continue
            sha = hashlib.sha256(raw).hexdigest()
            for scope in matching:
                exact_pos = article["pos"] == scope["pos"]
                slots = [
                    i for i, sense in enumerate(article.get("senses", ()))
                    if exact_pos and scope["gloss"] and any(
                        normalized_reading(g) == normalized_reading(scope["gloss"])
                        for g in sense.get("glosses", ())
                    )
                ]
                hits[scope["id"]].append({
                    "line": index, "sha256": sha, "pos": article["pos"],
                    "matching_gloss_slots": slots,
                    "etymology": bool(article.get("etymology_text")
                                      or article.get("etymology_templates")),
                    "source_pin": manifest["sha256"],
                })
    return hits


def reconcile(scope, articles, path):
    state = scope["state"]
    if state == "owner_excluded":
        diagnostic = "archived_exclusion"
    elif state == "routed_existing_scope":
        diagnostic = "routed_existing_scope"
    elif path:
        terminal = path["edges"][-1]
        binding = next(a for a in articles if a["line"] == terminal["line"])
        if binding["sha256"] != terminal["sha256"]:
            raise ValueError(f"Terminal article hash mismatch: {scope['id']}")
        diagnostic = ("new_path_same_pos_and_gloss" if binding["matching_gloss_slots"]
                      else "new_path_same_pos_needs_binding" if binding["pos"] == scope["pos"]
                      else "new_path_different_pos_needs_binding")
    elif state == "candidate_only":
        diagnostic = "existing_candidate_still_requires_scope_review"
    elif any(a["matching_gloss_slots"] for a in articles):
        diagnostic = "reading_attested_chain_still_open"
    elif articles:
        diagnostic = "title_attested_reading_still_open"
    elif scope["evidence"]["supplementary_dictionary"] or scope["evidence"]["dictionary"]:
        diagnostic = "title_only_in_previous_sources"
    else:
        diagnostic = "no_title_in_checked_dictionary_editions"
    return {
        "id": scope["id"], "query": scope["query"], "family": scope["family"],
        "language": scope["language"], "word": scope["word"], "lexeme_id": scope["lexeme_id"],
        "sense_id": scope["sense_id"], "previous_state": state, "previous_cause": scope["cause"],
        "diagnostic": diagnostic, "article_locators": articles,
        "typed_path": path,
    }


def run(args):
    receipt = {}
    all_rows = []
    known_native = {key(r) for r in read_rows(args.previous / "native-candidates.jsonl.gz")}
    all_candidates = set()
    started = time.monotonic()
    for language_name, language in LANGUAGES.items():
        previous_rows = list(read_rows(args.previous / "registry" / f"{language}.jsonl.gz"))
        run_dir = args.runs / language
        source = json.loads((run_dir / "receipt.json").read_text())
        archive = args.archives / f"{language_name}.jsonl.gz"
        check_pin(archive, source["source"]["sha256"])
        path = run_dir / "candidates.jsonl.gz"
        candidates = {key(candidate): candidate for candidate in read_rows(path)}
        if len(candidates) != source["new_pairs"]:
            raise ValueError(f"Candidate count or uniqueness mismatch: {language}")
        all_candidates.update(candidates)
        locators = collect(archive, previous_rows, language, source["source"])
        observed = [
            reconcile(row, locators[row["id"]], candidates.get(key(row))) for row in previous_rows
        ]
        all_rows.extend(observed)
        output = args.output / f"{language}.jsonl.gz"
        write_jsonl(output, observed)
        fresh = [
            row for row in observed if row["typed_path"] and row["previous_state"] == "unresolved"
        ]
        receipt[language] = {
            **source, "ledger_sha256": digest(output), "candidates_sha256": digest(path),
            "states": dict(Counter(row["diagnostic"] for row in observed)),
            "newly_routed_open_scopes": len(fresh),
            "known_excluded_scopes_hit": sum(
                row["previous_state"] == "owner_excluded" and bool(row["typed_path"]) for row in observed
            ),
            "direct_depth1_pairs": sum(len(x["edges"]) == 1 for x in candidates.values()),
        }
    # This split is scored after the experimental method is frozen and all source-only paths exist.
    held = Counter()
    with open_snapshot(args.inputs) as db:
        for row in read_rows(args.inputs / "frozen.jsonl.gz"):
            if row["split"] != "internal_validation" or not row["registered"]:
                continue
            held["rows"] += 1
            existing = proposal_present(db, key(row))
            held["base_hits"] += existing
            held["earlier_native_hits"] += not existing and key(row) in known_native
            held["edition_hits_after_native"] += (
                not existing and key(row) not in known_native and key(row) in all_candidates
            )
    summary = {
        "input_sha": "af3ed917d87e87500c0134c072d3baa02c09b0a5",
        "languages": receipt,
        "total_scopes": len(all_rows),
        "sources": "full dated per-language Kaikki archives and the prior frozen snapshot",
        "novel_spelling_pairs_after_earlier_native": len(all_candidates - known_native),
        "scopes_initially_without_title_found_in_full_edition": sum(
            r["previous_cause"] == "no_exact_headword_in_pinned_sources"
            and bool(r["article_locators"]) for r in all_rows
        ),
        "internal_validation": dict(held),
        "seconds": time.monotonic() - started,
    }
    (args.output / "receipt.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "runs", "archives", "output", "inputs"):
        parser.add_argument("--" + name, type=Path, required=True)
    run(parser.parse_args())

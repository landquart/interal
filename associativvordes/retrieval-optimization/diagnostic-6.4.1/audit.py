"""Reconcile and diagnose the frozen development misses against pinned evidence."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import resource
import tempfile
import time

from dictionary_forms import PINS as DICTIONARY_PINS, record_key, scan
from native import PINS as NATIVE_PINS, native_experiments
from retrieval import (
    GLEMM_PIN, INPUT_PINS, check_pin, confirmed_routes, dictionary_experiments,
    digest, glemm_experiments, open_snapshot, proposal_present,
)

from targeted import BASE_PIN, dictionary_records, locate_articles, relevant_articles

SOURCE_CLASSES = {
    "no_exact_carrier_in_pinned_sources": ("source_coverage", "no_exact_headword_in_pinned_sources"),
    "casefold_only": ("linguistic_review", "case_variant_requires_identity_check"),
    "carrier_no_path": ("linguistic_review", "headword_without_family_path"),
    "morphology_only": ("linguistic_review", "morphology_only_family_path_unproved"),
    "native_typed_ancestry": ("linguistic_review", "native_ancestry_family_path_unproved"),
    "etymology_scope_unresolved": ("linguistic_review", "dictionary_etymology_reading_unbound"),
    "exact_reading_and_etymology": ("linguistic_review", "reading_available_family_path_unproved"),
}
HISTORICAL_ROUTE = "native_linked_historical_anchors"


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as out:
        if path.suffix == ".gz":
            with gzip.GzipFile(filename="", fileobj=out, mode="wb", mtime=0) as compressed:
                write_rows(compressed, rows)
        else:
            write_rows(out, rows)
    Path(out.name).replace(path)


def write_rows(stream, rows):
    for row in rows:
        line = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        stream.write((line + "\n").encode())


def key(row):
    return row["query"], row["language"], row["word"]


def identity(row):
    return tuple(row[name] for name in ("family", "language", "word", "lexeme_id", "sense_id"))


def development_rows(db, path):
    check_pin(path, INPUT_PINS[path.name])
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["split"] != "development" or not row["registered"]:
                continue
            present = proposal_present(db, key(row))
            # The source freeze is scored at spelling level. Differences can only be
            # one of the explicitly additive layers and may never remove a prior hit.
            if row["retrieved"] and not present:
                raise ValueError(f"Frozen candidate disappeared: {row['id']}")
            rows.append((row, present))
    if (len(rows), sum(hit for _, hit in rows)) != (7108, 6308):
        raise ValueError("Unexpected development census")
    return rows


def exclusions(db):
    return {
        scope: dict(zip(("decision_id", "family", "language", "word", "lexeme_id", "sense_id"), fields))
        for scope, *fields in db.execute("""
            SELECT b.scope_id, o.id, o.family_id, e.language, e.word, e.lexeme_id, e.sense_id
            FROM batch_owner_review b JOIN owner_decision o ON o.id = b.decision_id
            JOIN owner_entry e ON e.id = o.entry_id WHERE o.status = 'excluded'
        """)
    }


def diagnose(row, sources, forms, current, accepted, excluded, native_hit, batch):
    category, cause = SOURCE_CLASSES[sources["state"]]
    state = "unresolved"
    decision = None
    if accepted:
        category, cause, state = "algorithm", "accepted_scope_missing_from_lookup", "routed_existing_scope"
        decision = accepted["decision_id"]
    elif excluded:
        category, cause, state = "archive", "archived_positive_rejected_for_this_sense", "owner_excluded"
        decision = excluded["decision_id"]
    elif native_hit:
        category, cause, state = "algorithm", "historical_headword_not_joined_to_native_graph", "candidate_only"
    elif batch and batch["status"] in {"documentary_inclusion_proposal", "reading_bound_requires_chain"}:
        category, cause = "linguistic_review", "prior_documentary_proposal_unresolved"
    elif any(x["historical_anchor_matches"] for x in current):
        category, cause = "linguistic_review", "typed_dictionary_template_requires_scope_binding"
    elif any(x["exact_reading"] and x["has_etymology"] for x in current) and sources["state"] in {
        "no_exact_carrier_in_pinned_sources", "etymology_scope_unresolved",
        "carrier_no_path", "morphology_only", "native_typed_ancestry",
    }:
        category, cause = "linguistic_review", "supplementary_reading_found_family_path_unproved"
    elif category == "source_coverage" and current:
        category, cause = "linguistic_review", "headword_only_in_supplementary_dictionary_editions"
    elif category == "source_coverage" and forms:
        category, cause = "linguistic_review", "dictionary_form_or_case_variant_requires_identity_check"

    old_dictionary = [[x["edition"], x["line"]] for x in sources["dictionary_articles"]]
    return {
        "id": row["id"], "query": row["query"], "family": row["family"], "language": row["language"],
        "word": row["word"], "lexeme_id": row["lexeme_id"], "sense_id": row["sense_id"],
        "pos": sources["pos"], "gloss": sources["gloss"], "archival_model": row["model_id"],
        "archival_role": row["role"], "category": category, "cause": cause, "state": state,
        "owner_decision_id": decision, "source_state": sources["state"],
        "previous_batch": batch,
        "evidence": {
            "dictionary": old_dictionary,
            "forms": forms,
            "supplementary_dictionary": current,
            "native_nodes": [x["node"] for x in sources["native_nodes"]],
            "glemm_locator_count": len(sources["glemm_locators"]),
            "archive_ids": [x["id"] for x in sources["archive_evidence"]],
        },
    }


def run(args):
    started = time.monotonic()
    with open_snapshot(args.inputs) as db:
        # Candidate builders run before opening any reference or worklist rows.
        routing = confirmed_routes(db)
        timer = time.monotonic()
        experiments = native_experiments(db, args.etymdb)
        costs = {"native_variants_joint": time.monotonic() - timer}
        timer = time.monotonic()
        for name, result in dictionary_experiments(db):
            experiments[name] = result
            costs[name] = time.monotonic() - timer
            timer = time.monotonic()
        morphology, glemm_census = glemm_experiments(db, args.glemm)
        costs["glemm_variants_joint"] = time.monotonic() - timer
        experiments.update(morphology)

        frame = development_rows(db, args.inputs / "frozen.jsonl.gz")
        missing = [row for row, hit in frame if not hit]
        path = args.inputs / "worklist.jsonl"
        check_pin(path, INPUT_PINS[path.name])
        with path.open(encoding="utf-8") as stream:
            sources = {row["id"]: row for row in map(json.loads, stream)}
        wanted = {record_key(row["language"], row["word"]) for row in sources.values()}
        forms = defaultdict(list)
        for edition, dictionary in (("de", args.wiktextract_de), ("ru", args.wiktextract_ru)):
            for witness in scan(dictionary, edition, wanted, args.cache):
                forms[record_key(witness["language"], witness["spelling"])].append(witness)

        previous_records = dictionary_records(args.inputs / "target-records.jsonl.gz", BASE_PIN)
        newest_records = dictionary_records(args.supplement, args.supplement_sha256) if args.supplement else []
        record_counts = {
            "previous": dict(Counter(x["status"] for x in previous_records)),
            "new": dict(Counter(x["status"] for x in newest_records)),
        }
        current_articles = locate_articles(db, [*previous_records, *newest_records])
        included = {identity(route): route for route in routing}
        excluded = exclusions(db)
        batch = {}
        for scope, status, payload in db.execute("SELECT scope_id, status, payload FROM batch_review_state"):
            previous = json.loads(payload)
            batch[scope] = {
                "status": status, "review_id": previous.get("review_id"),
                "branch_id": previous.get("branch_id"), "remaining_gate": previous.get("remaining_gate"),
            }
        negative_spellings = {
            (family.replace("et11:family:", "et11:element:", 1), language, word)
            for family, language, word in db.execute("""
                SELECT family, language, word FROM effective_decision
                WHERE status = 'excluded' AND family LIKE 'et11:family:%'
            """)
        }
        types = dict(db.execute("SELECT id, kind FROM query_metadata"))
        stats = defaultdict(Counter)
        by_type = defaultdict(Counter)
        for row, hit in frame:
            stats[row["language"]].update(["rows", "baseline_hit" if hit else "baseline_miss"])
            by_type[types[row["query"]]].update(["rows", "baseline_hit" if hit else "baseline_miss"])

        ledger = []
        for row in sorted(missing, key=lambda x: (x["language"], x["family"], x["word"], x["id"])):
            scope = row["id"]
            source = sources[scope]
            if any(row[name] != source[name] for name in
                   ("family", "language", "word", "lexeme_id", "sense_id", "query")):
                raise ValueError(f"Worklist identity changed: {scope}")
            owner_yes, owner_no = included.get(identity(row)), excluded.get(scope)
            if owner_no and identity(owner_no) != identity(row):
                raise ValueError(f"Exclusion identity changed: {scope}")
            comparable_forms = [
                x for x in forms[record_key(row["language"], row["word"])]
                if (x["kind"] == "form" and not set(x.get("tags", ())) & {"abbreviation", "romanization"})
                or (x["kind"] == "headword" and x["spelling"] != row["word"])
            ]
            current = list(relevant_articles(row, current_articles.get((row["language"], row["word"]), ()),
                                             source["pos"], source["gloss"]))
            record = diagnose(row, source, comparable_forms, current, owner_yes, owner_no,
                              key(row) in experiments[HISTORICAL_ROUTE], batch.get(scope))
            record["element_type"] = types[row["query"]]
            stats[row["language"]][record["state"]] += 1
            by_type[record["element_type"]][record["state"]] += 1
            ledger.append(record)

        experiment_metrics = {}
        for name, candidates in experiments.items():
            hits = [row for row in missing if key(row) in candidates]
            languages = Counter(row["language"] for row in hits)
            experiment_metrics[name] = {
                "new_spelling_pairs": len(candidates),
                "archived_spelling_hits": len(hits),
                "prior_decision_overlap": sum(identity(row) in included for row in hits),
                "scoped_owner_exclusion_overlap": sum(row["id"] in excluded for row in hits),
                "by_language": dict(sorted(languages.items())),
                "new_pairs_by_language": dict(Counter(lang for _, lang, _ in candidates)),
                "spelling_conflicts_with_existing_exclusions": len(candidates.keys() & negative_spellings),
                "linguistic_false_positive_count": None,
                "by_element_type": dict(Counter(types[row["query"]] for row in hits)),
                "by_source_state": dict(Counter(sources[row["id"]]["state"] for row in hits)),
                "hits": [{"id": row["id"], "key": key(row), "witness": candidates[key(row)]} for row in hits],
                "original_candidates_removed": 0,
            }

    for name in ("base.sqlite", "chain.sqlite", "glemm.sqlite"):
        check_pin(args.inputs / name, INPUT_PINS[name])
    write_jsonl(args.output / "confirmed-routes.jsonl", routing)
    for language in sorted(stats):
        write_jsonl(args.output / "registry" / f"{language}.jsonl.gz",
                    (row for row in ledger if row["language"] == language))
    candidate_output = args.output / "native-candidates.jsonl.gz"
    write_jsonl(candidate_output, (
            {"query": q, "language": language, "word": word, "status": "candidate_only", **details}
            for (q, language, word), details in sorted(experiments[HISTORICAL_ROUTE].items())
    ))
    result = {
        "schema": "interal/6.4.1-development-diagnostic/1",
        "inputs": {**INPUT_PINS, "GLeMM": GLEMM_PIN,
                   "Wiktextract": DICTIONARY_PINS, "EtymDB_tables": NATIVE_PINS,
                   "target-records.jsonl.gz": BASE_PIN, "new_dictionary": args.supplement_sha256},
        "development": len(frame),
        "baseline_hits": len(frame) - len(missing),
        "baseline_misses": len(missing),
        "missing_unique_spelling_pairs": len({key(row) for row in missing}),
        "states": dict(Counter(row["state"] for row in ledger)),
        "causes": dict(Counter(row["cause"] for row in ledger)),
        "by_language": stats,
        "by_element_type": by_type,
        "experiments": experiment_metrics,
        "supplementary_dictionary": {
            "source_records": record_counts,
            "registry_scopes_with_headword": sum(bool(r["evidence"]["supplementary_dictionary"]) for r in ledger),
            "formerly_without_carrier_with_supplementary_headword": sum(
                r["source_state"] == "no_exact_carrier_in_pinned_sources"
                and bool(r["evidence"]["supplementary_dictionary"]) for r in ledger
            ),
            "archive_readings_matched_exactly": sum(
                any(a["exact_reading"] for a in r["evidence"]["supplementary_dictionary"]) for r in ledger
            ),
            "typed_templates_matched_to_family": sum(
                any(a["historical_anchor_matches"] for a in r["evidence"]["supplementary_dictionary"])
                for r in ledger
            ),
        },
        "glemm_source_rows": glemm_census,
        "owner_routes": len(routing),
        "candidate_archive_sha256": digest(candidate_output),
        "output_pins": {
            path.relative_to(args.output).as_posix(): digest(path)
            for path in sorted([args.output / "confirmed-routes.jsonl", *args.output.glob("registry/*.jsonl.gz")])
        },
        "seconds": time.monotonic() - started,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "experiment_seconds": costs,
        "new_memberships": 0,
        "production_changed": False,
        "independent_test_used": False,
    }
    (args.output / "receipt.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                              encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "etymdb", "glemm", "wiktextract-de", "wiktextract-ru", "cache", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--supplement", type=Path)
    parser.add_argument("--supplement-sha256")
    args = parser.parse_args()
    if bool(args.supplement) != bool(args.supplement_sha256):
        parser.error("--supplement and --supplement-sha256 must be used together")
    run(args)

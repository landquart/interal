"""Reconcile 6.4.1 gaps with pinned project records at exact sense scope."""

import argparse
import base64
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import lzma
from pathlib import Path
import unicodedata
from xml.etree import ElementTree
from zipfile import ZipFile

from audit import write_jsonl
from reconcile_edition import read_rows
from retrieval import check_pin, digest, open_snapshot

STAGE02_PIN = "2592c8ebe8a20c49756bf07d0c823baf67458dad8de406f0304be1ca6177e7da"
STAGE11_PIN = "1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72"
STAGE02_TABLE = "registry_final.tsv"
STAGE11_TABLE = "source_rows.jsonl"
XML_MEMBER = "customXml/item2.xml"
EDITORIAL_TITLES = {
    "305": ("pedómetro (шагомер)", "pedómetro"),
    "10686": ("signatura (устар.)", "signatura"),
}


def sha(content):
    return hashlib.sha256(content).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text or "").split())


def stage02_records(path):
    check_pin(path, STAGE02_PIN)
    with ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read(XML_MEMBER))
    if (root.get("accepted"), root.get("acceptance_scope"), root.get("current_registry")) != (
        "true", "35_memberships_only", STAGE02_TABLE
    ):
        raise ValueError("Unexpected Stage 02 acceptance metadata")
    node, = [x for x in root if x.get("name") == STAGE02_TABLE and x.get("encoding") == "xz-base64"]
    content = lzma.decompress(base64.b64decode(node.text, validate=True))
    if sha(content) != node.get("sha256"):
        raise ValueError("Stage 02 table pin failed")
    rows = {}
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), delimiter="\t")
    for record in reader:
        if record["id"] in rows:
            raise ValueError(f"Duplicate Stage 02 row ID: {record['id']}")
        rows[record["id"]] = (record, reader.line_num)
    return rows, sha(content)


def stage11_records(path, wanted):
    check_pin(path, STAGE11_PIN)
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read("database/SHA256SUMS.json"))
        raw = archive.read(f"database/{STAGE11_TABLE}")
        decisions = archive.read("database/decisions.jsonl")
    pins = {STAGE11_TABLE: sha(raw), "decisions.jsonl": sha(decisions)}
    if any(value != manifest[name] for name, value in pins.items()):
        raise ValueError("Stage 1.1 table pin failed")
    rows = {}
    for line, item in enumerate(map(json.loads, raw.splitlines()), 1):
        if item["membership_id"] not in wanted:
            continue
        if item["membership_id"] in rows:
            raise ValueError(f"Duplicate Stage 1.1 scope: {item['membership_id']}")
        rows[item["membership_id"]] = (item, line)
    frequency_removals = {
        row["membership_id"]: dict(id=row["id"], line=line, reason=row["reason"])
        for line, row in enumerate(map(json.loads, decisions.splitlines()), 1)
        if row.get("exclusion_class") == "frequency_only"
        and row.get("working_decision") == "excluded_from_working_register"
    }
    return rows, frequency_removals, pins


def match_fields(scope, original, source_id, aliases, allow_editorial=False):
    family = scope["family"].removeprefix("et11:family:")
    title = original["word"]
    annotation = (allow_editorial and EDITORIAL_TITLES.get(source_id) == (title, scope["word"]))
    checks = {
        "source_row_id": original["id"] == source_id,
        "family": original["family"] in {family, *aliases},
        "language": scope["language"] == original["language"],
        "word": normalized(scope["word"]) == normalized(title) or annotation,
        "pos": scope["pos"] == original["pos"],
        "gloss": normalized(scope["gloss"]) == normalized(original["sense"]),
        "formal_chain": bool(original["formal_chain"].strip()),
        "source_reference": bool(original["sources"].strip()),
        "prior_confirmed": original["current_status"] == "confirmed",
    }
    return [k for k, ok in checks.items() if not ok], bool(annotation)


def reconcile(db, scopes, routes, accepted, working, frequency_removals):
    catalog = {
        scope: (family, language, word, lexeme, sense, json.loads(payload))
        for scope, family, language, word, lexeme, sense, payload in db.execute("""
            SELECT id, family, language, word, lexeme_id, sense_id, payload
            FROM archival_diagnostic WHERE split='development'
        """)
    }
    aliases = {
        query: json.loads(labels) if labels is not None else ()
        for query, labels in db.execute(
            "SELECT id, json_extract(payload, '$.previous_labels') FROM query_metadata"
        )
    }
    owner = defaultdict(list)
    for family, language, word, lexeme, sense, status, decision in db.execute("""
        SELECT d.family_id, e.language, e.word, e.lexeme_id, e.sense_id, d.status, d.id
        FROM owner_decision d JOIN owner_entry e ON d.entry_id=e.id
        WHERE d.status IN ('eligible','excluded')
    """):
        owner[family, language, word, lexeme, sense].append((status, decision))
    result = []
    fields = ("family", "language", "word", "lexeme_id", "sense_id")
    for scope in scopes:
        row = dict(zip(fields, (scope[k] for k in fields)))
        scope_id = scope["id"]
        stable = tuple(row.values())
        previous = scope["state"]
        db_row = catalog[scope_id]
        if (stable[1:] != db_row[1:5] or normalized(scope["gloss"]) != normalized(db_row[-1]["gloss"])
                or (db_row[0] != stable[0] and db_row[-1].get("family_label_id") != stable[0])):
            raise ValueError(f"Archived identity drift for {scope_id}")
        source_id = db_row[-1]["locator"]["source_record_id"]
        saved = accepted.get(source_id)
        archived = working.get(scope_id) if saved is None else None
        row.update(id=scope_id, query=scope["query"], previous_state=previous,
                   already_routed_as_candidate=previous == "candidate_only" or bool(routes[scope_id]["typed_path"]))
        decision = owner.get(stable, ())
        if previous == "owner_excluded" or any(status == "excluded" for status, _ in decision):
            row.update(status="later_exclusion", stage02_source_status=saved[0]["current_status"] if saved else None,
                       decision_ids=[i for s, i in decision if s == "excluded"])
        elif previous == "routed_existing_scope":
            row.update(status="existing_owner_route", decision_ids=[scope["owner_decision_id"]])
        elif saved or archived:
            record, line = saved or archived
            if archived:
                if record["locator"]["source_record_id"] != source_id:
                    raise ValueError(f"Stage 1.1 ID mismatch: {scope_id}")
                record = record["raw"]
            mismatch, editorial = match_fields(scope, record, source_id,
                                                aliases[scope["query"]], bool(saved))
            if archived and record["correction_status"] != "added":
                mismatch.append("extension_record")
            frequency = None
            if db_row[0] != stable[0]:
                row["effective_state"] = db_row[-1]["effective_state"]
                frequency = frequency_removals.get(scope_id) if saved else None
                if frequency:
                    row["frequency_decision"] = frequency
                else:
                    mismatch.append("effective_family_unassigned")
            row.update(
                status="identity_or_evidence_open" if mismatch else
                       "frequency_only_hold" if frequency else
                       "stage02_archived_confirmation" if saved else "stage11_provisional_evidence",
                mismatch=mismatch, editorial_word_annotation=editorial,
                source={
                    "record_id": source_id, "family_label": record["family"], "word": record["word"],
                    "table": STAGE02_TABLE if saved else STAGE11_TABLE, "line": line,
                    "formal_chain_sha256": sha(record["formal_chain"].encode()),
                    "sources": record["sources"],
                },
            )
        else:
            row.update(status="archive_row_missing", source_record_id=source_id)
        result.append(row)
    return result


def run(args):
    with open_snapshot(args.inputs) as db:
        scopes = sorted(
            (row for path in (args.previous / "registry").glob("*.jsonl.gz") for row in read_rows(path)),
            key=lambda row: int(row["id"].rsplit(":", 1)[-1]),
        )
        routes = {row["id"]: row for path in (args.previous / "edition-ledger").glob("*.jsonl.gz")
                  for row in read_rows(path)}
        if len(scopes) != len(routes) or {r["id"] for r in scopes} != routes.keys():
            raise ValueError("Frozen review scope mismatch")
        stage02, accepted_pin = stage02_records(args.accepted)
        stage11, frequency_removals, working_pins = stage11_records(
            args.working, {r["id"] for r in scopes}
        )
        results = reconcile(db, scopes, routes, stage02, stage11, frequency_removals)
    args.output.mkdir(parents=True, exist_ok=True)
    artifact = args.output / "routes.jsonl.gz"
    write_jsonl(artifact, results)
    counts = Counter(row["status"] for row in results)
    previous_receipt = json.loads((args.previous / "receipt.json").read_text())
    baseline = previous_receipt["baseline_hits"]
    denominator = previous_receipt["development"]
    saved_routes = baseline + counts["stage02_archived_confirmation"] + counts["existing_owner_route"]
    unresolved = counts["identity_or_evidence_open"] + counts["archive_row_missing"]
    report = {
        "source_pins": {"stage02": STAGE02_PIN, "stage11": STAGE11_PIN,
                        STAGE02_TABLE: accepted_pin, **working_pins},
        "route_pin": digest(artifact),
        "previous_commit": "3dec2e3c8529f7511b47f3ce4dff3e1042bf4c5b",
        "counts": dict(counts),
        "reconciliation_complete": len(results) == previous_receipt["baseline_misses"] and unresolved == 0,
        "diagnostic_coverage": {
            "development_rows": denominator,
            "baseline_spelling_hits": baseline,
            "available_through_baseline_or_previously_confirmed_scope": saved_routes,
            "available_including_provisional_archive_routes": saved_routes + counts["stage11_provisional_evidence"],
        },
        "new_scientific_labels": 0,
        "production_changed": False,
        "by_language": {language: dict(Counter(r["status"] for r in results if r["language"] == language))
                        for language in ("de", "en", "es", "fr", "it", "ru")},
        "former_family_labels": sum(
            "source" in row and row["source"]["family_label"] != row["family"].removeprefix("et11:family:")
            for row in results
        ),
        "new_archived_confirmation_routes_beyond_candidates": sum(
            row["status"] == "stage02_archived_confirmation" and not row["already_routed_as_candidate"]
            for row in results
        ),
        "new_provisional_routes_beyond_candidates": sum(
            row["status"] == "stage11_provisional_evidence" and not row["already_routed_as_candidate"]
            for row in results
        ),
        "older_confirmations_overridden_by_exclusion": sum(
            row.get("stage02_source_status") == "confirmed" for row in results
        ),
    }
    (args.output / "receipt.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "previous", "accepted", "working", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    run(parser.parse_args())

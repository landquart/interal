"""Reconcile published 6.4.1 diagnostics without rerunning immutable source scans."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

PINS = {
    "raw": "5c9f18f1bbbf5b67d62be1cfa6c58b53118006a221128a6c9fd4b051be8b64ab",
    "archive": "e8c6e4c1b71d5fb90bd19c7e48103032456789d339b2e985c2b7855694a84e73",
    "derivatives": "1df074d8da4ba96a6fa068a4eacb664d40a995585ad2d58d7649a7d49e5aa7f8",
    "redo_scope": "c0a384e506e4f00171f2717504ec85699458471f9461e3a1707fcd5d77d65f3d",
    "review": "73ed6fb55bd4b5d5b45d6b09fc111e84a83de0a289b2d929d956964792d7460e",
    "owner": "4442f0945d4e8677221b4d394b9f7d6c5a6b2daa45028fbad19a32a88fc65466",
}
POS_WITNESSES = {"explicit_same_pos_candidate", "matching_definition_and_pos", "pos_only_candidate"}
KEYS = ("id", "family", "language", "word", "lexeme_id", "sense_id")


def check(key, payload):
    if sha256(payload).hexdigest() != PINS[key]:
        raise ValueError(f"{key}: changed input")
    return payload


def index(records):
    out = {}
    for row in records:
        if row["id"] in out:
            raise ValueError(f"duplicate scope: {row['id']}")
        out[row["id"]] = row
    return out


def zip_rows(path, key, member):
    with ZipFile(path) as z:
        return index(map(json.loads, check(key, z.read(member)).splitlines()))


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def reconcile(redo, raw, exact, review, owner):
    prev = zip_rows(redo, "redo_scope", "scope_review/diagnostic-800.jsonl")
    scan = zip_rows(raw, "raw", "result/development-800.jsonl")
    routes = zip_rows(exact, "archive", "exact/exact-archive-800.jsonl")
    novel = zip_rows(exact, "derivatives", "audit/novel-spelling-review.jsonl")
    doc = index(json.loads(check("review", review.read_bytes()))["entries"])
    own = index(json.loads(check("owner", owner.read_bytes()))["entries"])
    if len(scan) != 800 or not (scan.keys() == routes.keys() == prev.keys()):
        raise ValueError("the 800-case development census changed")
    if len(doc) != 45 or len(own) != 3 or len(novel) != 23:
        raise ValueError("unexpected extension counts")
    if doc.keys() != {i for i in routes if routes[i]["status"] == "stage11_provisional_evidence"}:
        raise ValueError("documentary audit does not match provisional scopes")
    if own.keys() != {i for i in doc if doc[i]["classification"] == "exact_reading_open"} or not novel.keys() <= scan.keys():
        raise ValueError("misplaced exact annotation or new spelling candidate")
    out = []
    summary = defaultdict(Counter)
    unresolved = Counter()
    unmapped = Counter()
    for i, row in sorted(scan.items()):
        s, a, n, d, o = prev[i], routes[i], novel.get(i), doc.get(i), own.get(i)
        identity = {k: row[k] for k in KEYS}
        for other in (s, a, n, d, o):
            if other is not None and any(other[k] != v for k, v in identity.items()):
                raise ValueError(f"{i}: source identity mismatch")
        if s["archival_disposition"] != a["status"] or row["archival_disposition"] != a["status"]:
            raise ValueError(f"{i}: archival disposition mismatch")
        discovered = row["prior_spelling_hit"]
        if discovered != a["previous_spelling_discovery_hit"]:
            raise ValueError(f"{i}: spelling baseline mismatch")
        derivative = n["classification"] if n else None
        new = derivative in POS_WITNESSES
        if new and (discovered or a["status"] != "stage02_archived_confirmation" or row["owner_excluded"]):
            raise ValueError(f"{i}: extension not disjoint or not eligible for discovery census")
        flags = summary[row["language"]]
        flags["original_gaps"] += 1
        flags["previous_spelling_hits"] += discovered
        flags["new_pos_consistent_derivative_candidates"] += new
        flags["still_without_spelling_route"] += not (discovered or new)
        flags["archive_exact_route"] += a["confirmed_archive_route_available"]
        if not (discovered or new):
            unresolved[a["status"]] += 1
            unmapped[(a["status"],row["full_replay_status"],s["source_search_reason"])] += 1
        out.append({
            **identity, "pos":row["pos"], "source_diagnostic":s["source_search_reason"],
            "source_scan_state":row["full_replay_status"], "prior_567_diagnostic":s["redo567_reason"],
            "archive_status":a["status"], "exact_lookup_state":a["exact_lookup_state"],
            "archive_exact_route":a["confirmed_archive_route_available"],
            "spelling_candidate_before_derivatives":discovered,
            "derivative_candidate_class":derivative, "spelling_candidate_after_derivatives":discovered or new,
            "documentary_class":d["classification"] if d else None,
            "owner_exact_reading_outcome":o["outcome"] if o else None,
        })
    totals = sum((x["previous_spelling_hits"]+x["new_pos_consistent_derivative_candidates"] for x in summary.values()))
    if totals != 279 or sum(unresolved.values()) != 521:
        raise ValueError("discovery census differs from the published 6,587/7,108")
    report = {"schema":"interal/6.4.1/development-gap-handoff/1","scope":"registered_development_only",
              "original_spelling_coverage":{"hits":6308,"total":7108},
              "final_spelling_candidate_coverage":{"hits":6308+totals,"total":7108},
              "other_development_rows_outside_registered_metric":543,
              "by_language":dict(summary),"remaining_without_spelling_route":dict(unresolved),
              "remaining_source_diagnostics":[{"archival_status":a,"raw_scan_state":s,"earlier_diagnostic":r,"count":v}
                                             for (a,s,r),v in sorted(unmapped.items())],
              "independent_recall_measured":False, "normative_membership_changed":False, "production_changed":False}
    return out, report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("redo","raw","exact","review","owner","output"):
        p.add_argument("--"+key,type=Path,required=True)
    opts=vars(p.parse_args())
    output=opts.pop("output")
    rows, receipt=reconcile(**opts)
    output.mkdir(parents=True,exist_ok=True)
    body=("".join(encode(r)+"\n" for r in rows)).encode()
    receipt["reconciled_800_sha256"]=sha256(body).hexdigest()
    (output/"reconciled-800.jsonl").write_bytes(body)
    (output/"reconciled-800-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")

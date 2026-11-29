#!/usr/bin/env python3
"""Verify recovered sources, link them to historical import receipts and count SWOW rows."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

BASE = Path("associativvordes")
sys.path.insert(0, str(BASE / "importers"))
from morphology_import import binary_stream, validate_lock  # reuse lock and container handling


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-root", type=Path, required=True)
    parser.add_argument("--new-audit-results", type=Path, required=True)
    args = parser.parse_args()
    lock_path = Path("data/morphology-evidence/sources/source-lock.json")
    lock = json.loads(lock_path.read_bytes())
    archive = Path("audit/associative-external-preparation/import-validation")
    source_census = {row["artifact"]:row for row in json.loads((archive/"SOURCE-COUNTS.json").read_bytes())}
    historical = {r["artifact"]: r for m in archive.glob("*-manifest.json")
                  for r in json.loads(m.read_bytes()).get("reports", [])}
    inventory, stats = [], Counter()
    for a in lock["artifacts"]:
        path = args.raw_root / a["path"]
        row = {**a, "historical_physical_inventory": source_census.get(a["id"]),
               "historical_import_receipt": historical.get(a["id"]),
               "production_v5": False, "role": "offline morphology/evidence"}
        if path.is_file():
            validate_lock({**lock,"artifacts":[a]},args.raw_root.resolve())
            with binary_stream(path,a) as stream:
                count = sum(1 for _ in stream)
            row.update(raw_status="sha256_verified", observed_physical_lines=count)
        else:
            row["raw_status"] = "unavailable"
        stats[f'{a["source"]}:{row["raw_status"]}'] += 1
        inventory.append(row)
    swow = {}
    for path in sorted((BASE/"swow_association_strength").glob("*/*.csv")):
        with path.open("rb") as stream:
            header = next(stream).decode("utf-8-sig").strip()
            data_lines = sum(1 for _ in stream)
        swow[str(path.relative_to(BASE/"swow_association_strength"))] = {
            "sha256": sha(path), "bytes": path.stat().st_size, "physical_data_lines": data_lines, "header":header,
        }
    new_receipts = {p.name: json.loads(p.read_bytes()) for p in sorted(args.new_audit_results.glob("*-audit.json"))}
    prod_root = BASE/"family-index-v5"
    manifest = json.loads((prod_root/"manifest.json").read_bytes())
    print(json.dumps({
        "repo_head": subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "lock_sha256": sha(lock_path), "raw_stats":stats, "morphology_source_inventory":inventory,
        "independent_fresh_import_receipts": new_receipts, "swow_calculator_assets_not_membership_inputs":swow,
        "v5_manifest_sha256":sha(prod_root/"manifest.json"),
        "v5_etymology_import_lock":manifest["provenance"]["input_lock"],
        "v5_historical_matched_rows":json.loads((prod_root/"report.json").read_bytes())["etymology_coverage"],
    },ensure_ascii=False,indent=2,sort_keys=True))


if __name__=="__main__":
    main()

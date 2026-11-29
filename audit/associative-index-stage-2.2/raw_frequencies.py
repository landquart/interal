#!/usr/bin/env python3
"""Follow accepted-row receipts back to current original files and recompute IPM."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
import gzip
import hashlib
import io
import json
from pathlib import Path
import zipfile

BASE = Path("associativvordes/frequency lists")
MICRO = Decimal("0.000001")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def journal(archive, member):
    return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=archive.open(member)),
                                           encoding="utf-8", newline=""), delimiter="\t")


def verify_scores(path, expected):
    ranked = json.loads(path.read_bytes(), parse_float=Decimal)
    have = {word: Decimal(score) for item in ranked.values() for word, score in item.items()}
    rounded = {word: score.quantize(MICRO, rounding=ROUND_HALF_UP) for word, score in expected.items()}
    return {"production_json_sha256":digest(path), "production_keys":len(have),
            "recomputed_keys":len(rounded), "missing_keys":len(rounded.keys()-have.keys()),
            "extra_keys":len(have.keys()-rounded.keys()),
            "different_scores":sum(have[key] != rounded[key] for key in have.keys() & rounded.keys())}


def lexik(path, instructions):
    count, positions = Counter(), Counter()
    scores = defaultdict(Decimal)
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        for row in reader:
            count["source_rows"] += 1
            positions[row["upos"]] += 1
            ipm = Decimal(row["freq_wikipedia"] or "0")
            count["wiki_positive_rows"] += ipm > 0
            count["gutenberg_positive_rows"] += Decimal(row["freq_gutenberg"] or "0") > 0
            trace = instructions.get(reader.line_num)
            if trace:
                count["accepted_trace_rows"] += 1
                count["trace_mismatch"] += not (
                    row["lemme"] == trace["source_lemma"] and row["upos"] == trace["pos"]
                    and ipm == Decimal(trace["source_ipm"]))
                scores[trace["output_lemma"]] += ipm
    assert count["accepted_trace_rows"] == len(instructions)
    return {"source_sha256":digest(path), "counts":count, "pos":positions,
            "results":verify_scores(BASE/"fr/lexik.wikipedia.lemma.cleaned_ipm6.json", scores)}


def lifcach(path, instructions):
    count, positions = Counter(), Counter()
    scores = defaultdict(Decimal)
    with zipfile.ZipFile(path) as archive:
        name = next(name for name in archive.namelist() if name.endswith(".csv"))
        with archive.open(name) as source:
            reader = csv.reader(io.TextIOWrapper(source, encoding="cp1252", newline=""))
            columns = next(reader)
            totals = next(reader)
            denominator = Decimal(totals[2].replace(",", ""))
            for word, pos, raw_count, ipm, *cells in reader:
                absolute = int(raw_count.replace(",", ""))
                count["source_rows"] += 1
                count["absolute_all_rows"] += absolute
                count["subcorpus_count_mismatches"] += sum(int(c.replace(",", "").strip() or "0") for c in cells) != absolute
                count["subcorpus_width_mismatches"] += len(cells) != len(columns[4:])
                positions[pos] += 1
                trace = instructions.get(reader.line_num)
                if trace:
                    count["accepted_trace_rows"] += 1
                    count["trace_mismatch"] += not (word == trace["source_lemma"] and pos == trace["pos"]
                                                    and absolute == int(trace["count"]))
                    scores[trace["output_lemma"]] += Decimal(absolute)
    assert count["accepted_trace_rows"] == len(instructions)
    return {"source_sha256":digest(path), "counts":count, "pos":positions,
            "declared_denominator":int(denominator),
            "results":verify_scores(BASE/"es/lifcach_1.1_all.lemma.cleaned_ipm6.json",
                                   {word: absolute*1_000_000/denominator for word,absolute in scores.items()})}


def dlexdb(path, archive_path):
    count = Counter()
    scores = {}
    with zipfile.ZipFile(archive_path) as archive:
        trace = {int(r["source_line"]):r for r in journal(archive,"dlexdb_accepted.tsv.gz")}
        old = json.loads(archive.read("dlexdb_metrics.json"))
    digest_actual = digest(path)
    denominator = Decimal(old["corpus_tokens"])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        for row in reader:
            count["source_rows"] += 1
            n = int(row["lem_freq_abs"])
            count["absolute_all_rows"] += n
            count["positive"] += n > 0
            ipm = Decimal(n)*1_000_000/denominator
            count["raw_formula_discrepancies_over_1e_6"] += abs(Decimal(row["lem_freq_nor"])-ipm) > MICRO
            item = trace.get(reader.line_num)
            if item:
                count["accepted_trace_rows"] += 1
                count["trace_mismatch"] += not (row["lem_cit"] == item["raw_lemma"] and n == int(item["count"]))
                scores[item["normalized_lemma"]] = ipm
    assert count["accepted_trace_rows"] == len(trace)
    return {"source_sha256":digest_actual, "matches_prior_pin":digest_actual==old["input_sha256"],
            "counts":count,"declared_denominator":int(denominator),
            "historical_case_or_typography_collisions":old["output"]["case_and_typography_collisions"],
            "results":verify_scores(BASE/"de/dlexdb.lemma.cleaned_ipm6.json", scores)}


def main():
    p = argparse.ArgumentParser()
    for name in ["lexik","lifcach","dlexdb","frequency-audit","dlexdb-audit"]:
        p.add_argument("--"+name, type=Path, required=True)
    args = p.parse_args()
    traces = defaultdict(dict)
    with zipfile.ZipFile(args.frequency_audit) as archive:
        for row in journal(archive,"accepted_source_rows.tsv.gz"):
            traces[row["source"]][int(row["line"])] = row
    results = {"lexik":lexik(args.lexik,traces["wikipedia"]),
               "lifcach":lifcach(args.lifcach,traces["lifcach"]),
               "dlexdb":dlexdb(args.dlexdb,args.dlexdb_audit),
               "prior_frequency_audit_sha256":digest(args.frequency_audit),
               "prior_dlexdb_audit_sha256":digest(args.dlexdb_audit)}
    print(json.dumps(results,ensure_ascii=False,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()

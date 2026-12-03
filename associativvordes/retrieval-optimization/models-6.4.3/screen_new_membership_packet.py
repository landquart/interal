"""Conservative intake for owner annotation; does not decide membership."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sqlite3
import unicodedata


def key(lang, word):
    if not isinstance(lang, str) or not lang.strip() or not isinstance(word, str) or not word.strip():
        raise ValueError("review row lacks its language or lemma")
    return (lang.strip().casefold(), unicodedata.normalize("NFC", word.strip().casefold()))


def read_rows(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def read_db(p, query):
    with sqlite3.connect(Path(p).resolve().as_uri() + "?mode=ro", uri=True) as db:
        return db.execute(query).fetchall()


def scan(base, catalog, stage642, intake, stage643, proposals):
    stopped = defaultdict(set)
    def mark(lang, word, rule):
        stopped[key(lang, word)].add(rule)
    for lang, word, status in read_db(base, "SELECT e.language,e.word,d.status FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id"):
        if status in {"eligible", "excluded"}:
            mark(lang, word, "prior_owner_decision")
    for lang, word, _ in read_db(catalog, "SELECT language,lemma,eligibility FROM decision WHERE eligibility IN ('excluded','eligible')"):
        mark(lang, word, "prior_catalog_decision")
    for r in read_rows(intake):
        if r.get("status") in {"eligible", "excluded"} or r.get("owner_decision") in {"accept", "reject"}:
            mark(r["language"], r["word"], "prior_scoped_owner_decision")
    for r in read_rows(stage642 / "owner-boundary-response-642.jsonl.gz"):
        mark(r["language"], r["word"], "prior_owner_boundary")
    for file in ("finite-archive-boundary-decisions.jsonl.gz", "archive-boundary-addendum-9.jsonl.gz"):
        for r in read_rows(stage642 / file):
            if r["documentary_result"] in {"non_deformation_refuted_proposed", "documentary_non_deformation_supported"}:
                mark(r["language"], r["word"], "prior_documentary_boundary")
    for file in ("owner-exact-model-decisions-20261203-exclusions.jsonl.gz",
                 "owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz"):
        for r in read_rows(stage643 / file):
            mark(r["language"], r["word"], "prior_owner_exclusion_or_rank_boundary")
    decisions = json.loads((stage643 / "membership-manual-decisions-20261203.json").read_text())
    for r in decisions:
        for word in r["words"]:
            mark(r["language"], word, "recent_in_chat_decision")
    ready, held = [], []
    for r in read_rows(proposals):
        reasons = set(stopped[key(r["language"], r["word"])])
        if r["known_scopes"] or r["explicit_exclusions"]:
            reasons.add("candidate_carries_previous_scope")
        # No opening of reading_options here. Only emit a review identity.
        row = dict(language=r["language"], word=r["word"], query=r["query"])
        if reasons:
            held.append(dict(row, reasons=sorted(reasons)))
        else:
            ready.append(row)
    return dict(counts=dict(checked=len(ready)+len(held), held=len(held), provisionally_fresh=len(ready)),
                hold_reasons=dict(Counter(x for r in held for x in r["reasons"])),
                held=held, provisionally_fresh=ready,
                scope="intake only; checked known sources; no membership or word-level exclusion inferred")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for f in ("base", "catalog", "stage642", "intake", "stage643", "proposals", "out"):
        p.add_argument("--"+f, required=True, type=Path)
    a = p.parse_args()
    r = scan(a.base, a.catalog, a.stage642, a.intake, a.stage643, a.proposals)
    a.out.write_text(json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
    print(r["counts"])

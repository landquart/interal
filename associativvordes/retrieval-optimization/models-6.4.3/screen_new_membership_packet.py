"""Conservative intake for owner annotation; does not decide membership."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import gzip
import json
from pathlib import Path
import sqlite3
import unicodedata


# A documentary outcome holds the spelling for owner intake only. The source
# row remains the authority for the family and reading to which it applies.
DOCUMENTARY_REVIEWS = (
    ("first-batch-evidence-45.jsonl.gz", "evidence_status", {"confirmed"}),
    ("native-confirmed-branch-readings.jsonl.gz", "evidence_status", {"confirmed_documentary"}),
    ("native-extra-es-readings.jsonl.gz", "evidence_status", {"confirmed_documentary"}),
    ("english-affix-reading-decisions.jsonl.gz", "evidence_status", {"confirmed_documentary"}),
    ("exact-methodology-exclusion-controls.jsonl.gz", "status", {"exact_methodology_exclusion_by_article_slot"}),
    ("remaining-native-batch-decisions-240.jsonl.gz", "disposition", {"confirmed_documentary_current_correspondence"}),
    ("reviewed-current-forms-59.jsonl.gz", "evidence_status", {"confirmed_documentary_current_correspondence"}),
    ("finite-glemm-reading-decisions-19.jsonl.gz", "evidence_status", {"confirmed_documentary_current_correspondence"}),
    ("nested-terminal-boundary-results.jsonl.gz", "evidence_status",
     {"confirmed_documentary_current_correspondence", "documented_deformation_exact_agricultural_reading"}),
    ("documented-full-loans-4.jsonl.gz", "status", {"excluded_by_nondeformation_in_exact_family"}),
)


def key(lang, word):
    if not isinstance(lang, str) or not lang.strip() or not isinstance(word, str) or not word.strip():
        raise ValueError("review row lacks its language or lemma")
    return (lang.strip().casefold(), unicodedata.normalize("NFC", word.strip().casefold()))


def read_rows(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def read_db(p, query):
    with closing(sqlite3.connect(Path(p).resolve().as_uri() + "?mode=ro", uri=True)) as db:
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
    for file, field, outcomes in DOCUMENTARY_REVIEWS:
        for r in read_rows(stage642 / file):
            if r[field] in outcomes:
                mark(r["language"], r["word"], "prior_documentary_review")
    for file in ("owner-exact-model-decisions-20261203-exclusions.jsonl.gz",
                 "owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz"):
        for r in read_rows(stage643 / file):
            mark(r["language"], r["word"], "prior_owner_exclusion_or_rank_boundary")
    decisions = json.loads((stage643 / "membership-manual-decisions-20261203.json").read_text(encoding="utf-8"))
    for r in decisions:
        for word in r["words"]:
            mark(r["language"], word, "recent_in_chat_decision")
    for r in json.loads((stage643 / "membership-documentary-links-20261203.json").read_text(encoding="utf-8")):
        mark(r["language"], r["word"], "prior_documentary_review")
    bindings = stage643 / "native-membership-binding-resolution-20261203.json"
    if bindings.exists():
        for r in json.loads(bindings.read_text(encoding="utf-8"))["records"]:
            # Hold already reviewed spellings for owner intake only. A source
            # anomaly or evidence gap is not a family-wide exclusion.
            mark(r["language"], r["word"], "prior_scoped_binding_review")
            if r["normalized_form"] != r["word"]:
                mark(r["language"], r["normalized_form"], "prior_scoped_binding_review")
    for r in read_rows(stage643 / "stage643-development-registry-extension-rebind-queue.jsonl.gz"):
        mark(r["language"], r["word"], "confirmed_archive_pending_linkage")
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
    a.out.write_text(json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(r["counts"])


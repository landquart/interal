#!/usr/bin/env python3
"""Stage 6.2 scoped owner decisions and separate developer exclusions.
Read only the frozen source-reading DB; emit a deterministic decision overlay.
Never change documentary evidence, canonical memberships, production or independent gold.
Do not supply this file or its output to independent reviewers.
"""
import argparse
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

BASE = "62b6ff3a861eec8b65ae84876198f5b46e79d6e6"
DB_SHA = "e6ab0d0d2a5c500b03643522a121e900e1ca8664d1184aa0462a0977e329a865"
OWNER_WORKBOOK_SHA = "be7e926ed2abc242817dd1093ee6269c27e9ae893d8dbfa5f71c04563ac5dc59"
REVIEW_WORKBOOK_SHA = "0ec26e2101956c21f80dbfb38b4b562d925b9a9da19986a452eafeb11a425331"
UNIT = "E:10383"
ELEMENT = "stage44:element:inter"
ED = {
    "ru": "98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da",
    "de": "3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe",
}

def rid(ed, line, slot):
    return f"wiki:{ed}:{ED[ed]}:{line}:s{slot}"

def entry(cid, lang, lemma, authority, reason, readings=(), source_row=None, native_word=None):
    return {
        "unit": UNIT, "element_id": ELEMENT,
        "candidate": UNIT + ":" + str(cid),
        "language": lang, "lemma": lemma, "native_word": native_word or lemma,
        "authority": authority, "reason": reason,
        "reading_ids": [rid(*x) for x in readings],
        "etymdb_row": source_row,
        "decision": "excluded_from_this_family",
    }

# Owner explicitly rejected exactly these three lexemes.
OWNER = (
    entry(613824, "fr", "entretenir", "owner_explicit", "Owner: exclude from inter (between); four exact source readings.",
          tuple(("ru", 2428178, s) for s in range(4))),
    entry(983996, "es", "entredecir", "owner_explicit", "Owner: exclude from inter (between); source proposal without dictionary article.",
          source_row=1868967),
    entry(613823, "es", "entretener", "owner_explicit", "Owner: exclude from inter (between); exact reviewed source reading.",
          (("ru", 865678, 0),)),
)
# The owner asked whether inter -> intel was excluded; developer applies the
# documented deformation rule, without claiming explicit owner votes for these.
# Only this etymological branch and these exact source slots are addressed.
DEVELOPER = (
    entry(486021, "de", "Intelligenz", "developer_methodology", "intel- is a deformed inter- correspondence in this historical branch.",
          tuple(("de", 1556, s) for s in range(3)) + (("ru", 61302, 0),)),
    entry(154722, "fr", "intelligence", "developer_methodology", "intel- is a deformed inter- correspondence; do not infer acceptance from the earlier deferred reading.",
          tuple(("ru", 43234, s) for s in range(8))),
    entry(164884, "it", "intellighenzia", "developer_methodology", "intel- branch; source proposal only; no canonical identity inferred.",
          source_row=668134),
    entry(164882, "ru", "intelligéncija", "developer_methodology", "intel- branch; transliterated source proposal only; no new canonical lemma.",
          source_row=668112),
    entry(824604, "ru", "интеллигенция", "developer_methodology", "intel- is a deformed inter- correspondence in this historical branch.",
          tuple(("ru", 226761, s) for s in range(2)), native_word="intelligencija"),
)
# A secondary derivative cannot restore an excluded model merely by being
# a new spelling. Keep this as a model-path hold, not an owner negative label.
MODEL_HOLD = {
    "unit": UNIT, "element_id": ELEMENT, "candidate": UNIT + ":1296984",
    "language": "es", "lemma": "entretenimiento", "etymdb_row": 304068,
    "parent_candidate": UNIT + ":613823",
    "decision": "hold_excluded_model_path_pending_independent_sense_proof",
    "authority": "developer_model_scope",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def compile_overlay(db):
    require(db.execute("select 1 from alignment where unit=? and element_id=?", (UNIT, ELEMENT)).fetchone() is not None, "target alignment absent")
    result = []
    for record in (*OWNER, *DEVELOPER, MODEL_HOLD):
        c = db.execute("select unit,language,word from candidate where id=?", (record["candidate"],)).fetchone()
        # NFC comparison allows the exact EtymDB spelling to be stored normalized.
        import unicodedata
        nfc = lambda s: unicodedata.normalize("NFC", s)
        require(c is not None and c[:2] == (UNIT, record["language"]) and nfc(c[2]) == nfc(record.get("native_word", record["lemma"])), "candidate identity mismatch: " + record["candidate"])
        readings = record.get("reading_ids", [])
        actual = {r[0] for r in db.execute("select reading_id from candidate_reading where candidate=?", (record["candidate"],))}
        if readings:
            require(set(readings).issubset(actual), "unbound reading ID: " + record["candidate"])
            for reading in readings:
                require(db.execute("select reading_status from reading where id=?", (reading,)).fetchone() == ("unmarked_reading",), "not an exact lexical reading")
                result.append({**record, "scope": "exact_reading", "reading_id": reading})
        else:
            require(not actual, "unreviewed dictionary readings exist: " + record["candidate"])
            result.append({**record, "scope": "source_proposal", "reading_id": None})
    keys = [(r["unit"], r["element_id"], r["candidate"], r["reading_id"]) for r in result]
    require(len(keys) == len(set(keys)), "duplicate decision")
    return {
        "schema": "stage62-owner-decision-overlay/1",
        "base_commit": BASE, "source_db_sha256": DB_SHA,
        "owner_workbook_sha256": OWNER_WORKBOOK_SHA,
        "developer_workbook_sha256": REVIEW_WORKBOOK_SHA,
        "independent_gold": False, "production_changed": False,
        "stage62_complete": False, "canonical_memberships_created": 0,
        "decisions": sorted(result, key=lambda r: (r["candidate"], r["reading_id"] or "")),
    }

def lookup(overlay, unit, element, candidate, reading_id):
    return next((r["decision"] for r in overlay["decisions"] if
                 (r["unit"], r["element_id"], r["candidate"], r["reading_id"]) ==
                 (unit, element, candidate, reading_id)), None)

def self_test():
    # Synthetic test only; never presented as the frozen experiment.
    db = sqlite3.connect(":memory:")
    db.executescript("create table alignment(unit,element_id); create table candidate(id,unit,language,word); create table candidate_reading(candidate,reading_id); create table reading(id,reading_status);")
    db.execute("insert into alignment values (?,?)", (UNIT, ELEMENT))
    for r in (*OWNER, *DEVELOPER, MODEL_HOLD):
        db.execute("insert into candidate values (?,?,?,?)", (r["candidate"], UNIT, r["language"], r.get("native_word", r["lemma"])))
        for reading in r.get("reading_ids", []):
            db.execute("insert into candidate_reading values (?,?)", (r["candidate"], reading))
            db.execute("insert into reading values (?,?)", (reading, "unmarked_reading"))
    x = compile_overlay(db)
    require(x == compile_overlay(db), "non-determinism")
    require(len(x["decisions"]) == 23, "wrong decision count")
    require(sum(r["authority"] == "owner_explicit" for r in x["decisions"]) == 6, "owner scope")
    for r in x["decisions"]:
        k = (r["unit"], r["element_id"], r["candidate"], r["reading_id"])
        require(lookup(x, *k) == r["decision"], "lookup failed")
        for i in range(4):
            other = list(k); other[i] = str(other[i]) + ":other"
            require(lookup(x, *other) is None, "scope leak")
    db.execute("delete from candidate_reading where reading_id=?", (rid("ru", 2428178, 0),))
    try:
        compile_overlay(db)
    except ValueError:
        pass
    else:
        raise AssertionError("missing reading not rejected")
    db.execute("insert into candidate_reading values (?,?)", (OWNER[0]["candidate"], rid("ru", 2428178, 0)))
    db.execute("insert into candidate_reading values (?,?)", (OWNER[1]["candidate"], "unexpected-reading"))
    try:
        compile_overlay(db)
    except ValueError:
        pass
    else:
        raise AssertionError("unreviewed reading not rejected")
    print("Synthetic self-test passed: 23 scoped records; deterministic, 92 negative lookup controls, two invalid-input controls.")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--db", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    require(a.db is not None and a.out is not None, "--db and --out required")
    require(sha(a.db) == DB_SHA, "source DB lock mismatch")
    require(not a.out.exists(), "fresh output required")
    with sqlite3.connect(a.db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        overlay = compile_overlay(db)
    payload = json.dumps(overlay, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=a.out.parent, delete=False) as f:
        f.write(payload)
        tmp = Path(f.name)
    tmp.replace(a.out)
    print("Scoped owner/developer decision overlay written. No scientific acceptance inferred.")

if __name__ == "__main__":
    main()

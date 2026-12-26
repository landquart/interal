"""Combine the English and French corpus floors with the exact lexical decisions."""
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
BASE = "b635e3740792200ddf812cadf338e859c4dc56db19a8814d2355e1d1a5663a89"


def load_reviews():
    with (HERE / "morphology-r11.tsv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def install(db, reviews, fmc):
    db.execute("""create table d427_r11_formal_review(
        family text references family(id), language text, lemma text, scope text,
        formal_status text, form_source text, notes text, primary key(family,language,lemma,scope)
    ) without rowid""")
    db.execute("""create table d427_r11_primary_verdict(
        family text, language text, lemma text, scope text,
        corpus text, lower_ipm real, verdict text, primary key(family,language,lemma,scope),
        foreign key(family,language,lemma,scope) references d427_r11_formal_review
    ) without rowid""")
    db.execute("""create table d427_r11_noun_applicability(
        family text references family(id), language text, scope text, action_noun text,
        dictionary text, status text, notes text, primary key(family,language,scope)
    ) without rowid""")
    db.execute("""create table d427_r11_fmc_witness(
        family text references family(id), lemma text, scope text, block integer, record integer,
        document text, unicode_offset integer, primary key(family,lemma,scope,document)
    ) without rowid""")

    french = {entry["lemma"]: entry for entry in fmc["rows"]}
    for row in reviews:
        word, lang, scope = row["lemma"], row["lang"], row["scope"]
        (family,), = db.execute("""select distinct family from d427_r9_dictionary_review
            where language=? and lemma=? and target_scope=? and status in ('same_scope','needs_scope')""",
            (lang,word,scope)).fetchall()
        db.execute("insert into d427_r11_formal_review values(?,?,?,?,?,?,?)",
                   (family,lang,word,scope,row["formative_review"],row["source"],row["note"]))
        db.execute("insert into d427_r11_noun_applicability values(?,?,?,?,?,?,?)",
                   (family,lang,scope,row["noun"],row["noun_source"],"applicable_action_noun_is_derived",row["noun_note"]))
        if lang == "en":
            (corpus,lower,passes), = db.execute("""select corpus,lower_ipm,passes
                from d427_r10_corpus_floor where family=? and language=? and lemma=? and target_scope=?""",
                (family,lang,word,scope)).fetchall()
        else:
            entry = french[word]
            if entry["scope"] != scope:
                raise ValueError(f"Sense mismatch for {word}")
            if any(str(address[0]) not in fmc["block_hashes"] for address in entry["addresses"]):
                raise ValueError(f"Unverified corpus block for {word}")
            minimum = max(0,len(entry["addresses"]) - fmc["removed_document_bound"])
            lower = minimum * 1_000_000 / fmc["corpus_tokens"]
            passes = lower >= 0.5
            if (minimum,lower,passes) != (entry["minimum"],entry["lower_ipm"],entry["passes"]):
                raise ValueError(f"Inconsistent corpus floor for {word}")
            corpus = fmc["corpus"]
            db.executemany("insert into d427_r11_fmc_witness values(?,?,?,?,?,?,?)",
                           ((family,word,scope,*address) for address in entry["addresses"]))
        verdict = "primary_verb_confirmed_for_this_scope" if passes else "frequency_unresolved"
        db.execute("insert into d427_r11_primary_verdict values(?,?,?,?,?,?,?)",
                   (family,lang,word,scope,corpus,lower,verdict))

    db.execute("""create view d427_r11_national_status as
        select p.family,p.language,p.scope,p.lemma,p.verdict,n.action_noun,
               n.status as noun_status,
               'unresolved_primary_n_scope_and_frequency' as chain_status
        from d427_r11_primary_verdict p join d427_r11_noun_applicability n
        using(family,language,scope)""")


def run(source, destination):
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != BASE:
        raise ValueError("Expected the pinned D427 public r10 supplement")
    with destination.open("xb") as target:
        target.write(before)
    with sqlite3.connect(destination) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        install(db, load_reviews(), json.loads((HERE / "fmc-r11-receipt.json").read_bytes()))
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))

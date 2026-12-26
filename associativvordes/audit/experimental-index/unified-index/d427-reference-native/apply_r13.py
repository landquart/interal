"""Install Spanish scope assessments into a new copy of the D427 r12 supplement."""
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
BASE = "627d057e292b154dc95a7274cd5cd783eaaab971cfbb022a2d6e549f5111a683"


def install(db, morphology, receipt):
    db.execute("""create table d427_r13_fineweb_panel(
        family text references family(id), lemma text,scope text,candidate_documents integer,
        sample_n integer,positive_n integer,lower_ipm real,upper_ipm real,
        published_verb_tokens integer,published_verb_ipm real,
        primary key(family,lemma,scope)) without rowid""")
    db.execute("""create table d427_r13_fineweb_review(
        family text,lemma text,scope text,sample_index integer,source_part text,document text,
        start integer,surface text,positive integer,primary key(family,lemma,scope,sample_index),
        foreign key(family,lemma,scope) references d427_r13_fineweb_panel
    ) without rowid""")
    for row in morphology:
        lemma, scope = row["lemma"],row["scope"]
        (family,), = db.execute("""select distinct r.family from d427_r9_dictionary_review r
            join family f on f.id=r.family where r.language='es' and r.lemma=? and r.target_scope=? and f.form=?""",
            (lemma,scope,row["root"])).fetchall()
        entry = receipt["rows"][lemma]
        addresses = entry["sample_addresses"]
        positive = set(entry["positive_indices"])
        lower,upper = entry["panel_lower_ipm"],entry["panel_upper_ipm"]
        count,rate = entry["released_lemma_pos"]
        if not positive.issubset(range(len(addresses))) or not 0 <= lower <= upper:
            raise ValueError(f"Invalid panel for {lemma}")
        db.execute("insert into d427_r13_fineweb_panel values(?,?,?,?,?,?,?,?,?,?)",
                   (family,lemma,scope,entry["candidate_documents"],len(addresses),len(positive),lower,upper,count,rate))
        db.executemany("insert into d427_r13_fineweb_review values(?,?,?,?,?,?,?,?,?)",(
            (family,lemma,scope,index,*loc,index in positive) for index,loc in enumerate(addresses)
        ))
        db.execute("insert into d427_r11_formal_review values(?,?,?,?,?,?,?)",
                   (family,"es",lemma,scope,row["formal_status"],row["source"],row["note"]))
        if row["formal_status"] == "target_not_evidenced":
            verdict = "target_reading_not_evidenced_in_this_corpus_panel"
        elif rate < 0.5:
            verdict = "released_verb_frequency_below_threshold_in_this_source"
        else:
            verdict = "primary_verb_confirmed_for_this_scope" if lower >= 0.5 else "frequency_unresolved"
        db.execute("insert into d427_r11_primary_verdict values(?,?,?,?,?,?,?)",
                   (family,"es",lemma,scope,receipt["corpus"],lower,verdict))
        if lemma != "investir":
            noun_status = "applicable_action_noun_is_derived"
            noun_note = "The action noun has a separate nominal formative and only its sense of action is relevant here."
        else:
            noun_status = "action_noun_attested_other_etymological_route"
            noun_note = "Inversión continues inversio from the inverto route. It does not provide direct evidence for invest-."
        db.execute("insert into d427_r11_noun_applicability values(?,?,?,?,?,?,?)",
                   (family,"es",scope,row["noun"],f"https://dle.rae.es/{row['noun']}",noun_status,noun_note))


def install_remaining(db):
    db.execute("""create table d427_r13_pending_language(
        family text references family(id), language text, lemma text,scope text,
        status text, source text, primary key(family,language)) without rowid""")
    with (HERE/"remaining-r13.tsv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream,delimiter="\t"):
            (family,scope), = db.execute("""select distinct r.family,r.target_scope
                from d427_r9_dictionary_review r join family f on f.id=r.family
                where f.form=? and r.language=? and r.lemma=?""",
                (row["root"],row["lang"],row["word"])).fetchall()
            db.execute("insert into d427_r13_pending_language values(?,?,?,?,?,?)",
                       (family,row["lang"],row["word"],scope,row["status"],row["source"] or None))
    db.execute("""create view d427_r13_language_progress as
        select family,language,lemma,scope,verdict as verb_status,chain_status from d427_r11_national_status
        union all
        select family,language,lemma,scope,status,'unresolved_primary_inventory'
        from d427_r13_pending_language""")
    if db.execute("select count(*) from d427_r13_language_progress").fetchone() != (30,):
        raise ValueError("Expected five families and six languages")

def build(source, destination):
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != BASE:
        raise ValueError("Expected the pinned D427 public r12 supplement")
    with destination.open("xb") as target:
        target.write(before)
    with sqlite3.connect(destination) as db, (HERE/"es-morphology-r13.tsv").open(encoding="utf-8",newline="") as forms:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        install(db,csv.DictReader(forms,delimiter="\t"),json.loads((HERE/"es-r13-receipt.json").read_bytes()))
        install_remaining(db)
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    build(*(Path(arg) for arg in sys.argv[1:]))

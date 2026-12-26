"""Add INC decisions while retaining all D427 r11 rows."""
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
BASE = "6b74c2265408c2f60dbe4805928d599d285e4eee31fd39e8e2dbb67866859ef9"
SCOPES = {
    "abolire": "02427334-v", "punire": "02499629-v", "definire": "00957378-v",
    "investire": "02271137-v", "invitare": "01063695-v",
}


def install(db, receipt, morphology):
    db.execute("""create table d427_r12_inc_witness(
        family text references family(id), lemma text,scope text,document text,
        start integer,surface text,primary key(family,lemma,scope,document)
    ) without rowid""")
    for row in morphology:
        lemma = row["lemma"]
        scope = SCOPES[lemma]
        (family,), = db.execute("""select distinct r.family from d427_r9_dictionary_review r
            join family f on f.id=r.family where r.language='it' and r.lemma=? and r.target_scope=? and f.form=?""",
            (lemma,scope,row["root"])).fetchall()
        entry = receipt["rows"][lemma]
        addresses = entry["addresses"]
        floor = len(addresses) * 1_000_000 / receipt["corpus_tokens"]
        if (len(addresses),floor,floor>=0.5) != (entry["confirmed_minimum"],entry["lower_ipm"],entry["passes"]):
            raise ValueError(f"Inconsistent corpus floor for {lemma}")
        db.executemany("insert into d427_r12_inc_witness values(?,?,?,?,?,?)",
                       ((family,lemma,scope,*address) for address in addresses))
        db.execute("insert into d427_r11_formal_review values(?,?,?,?,?,?,?)",
                   (family,"it",lemma,scope,"admissible",row["source"],row["note"]))
        verdict = "primary_verb_confirmed_for_this_scope" if entry["passes"] else "frequency_unresolved"
        db.execute("insert into d427_r11_primary_verdict values(?,?,?,?,?,?,?)",
                   (family,"it",lemma,scope,"INC",floor,verdict))
        if row["noun"] == "invito":
            noun_status = "action_noun_candidate_needs_sense_frequency_and_morphology"
            note = "Treccani derives the noun from invitare. A request to attend and a token carrying the request are distinct. Assess the exact action reading and the function of -o before deciding primary status."
        else:
            noun_status = "applicable_action_noun_is_derived"
            note = "The action noun has a separate nominal formative. Scope of the action is kept distinct from its result, content or affected person."
        db.execute("insert into d427_r11_noun_applicability values(?,?,?,?,?,?,?)",
                   (family,"it",scope,row["noun"],row["noun_source"],noun_status,note))


def run(source, destination):
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != BASE:
        raise ValueError("Expected the pinned D427 public r11 supplement")
    with destination.open("xb") as target:
        target.write(before)
    with sqlite3.connect(destination) as db, (HERE/"it-morphology-r12.tsv").open(encoding="utf-8",newline="") as forms:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        install(db,json.loads((HERE/"inc-r12-receipt.json").read_bytes()),csv.DictReader(forms,delimiter="\t"))
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))

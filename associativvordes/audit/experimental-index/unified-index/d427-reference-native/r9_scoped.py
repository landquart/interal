"""Install scoped D427 r9 evidence on a working copy of the exact r8 SQLite."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

BASE = "3db1152f5f53c2faf5449f5c64002ccd2bfe78105e67fa9b845a40f25d478726"
LANGUAGES = ("en", "de", "fr", "es", "it", "ru")
SCOPES = {
    "abol": ("aboleo", "02427334-v", "00228283-n", "action_nominalization"),
    "pun": ("punio", "02499629-v", "01160342-n", "action_nominalization"),
    "defin": ("definio", "00957378-v", "06744396-n", "content_of_definition"),
    "invest": ("investio", "02271137-v", "01099436-n", "action_nominalization"),
    "invit": ("invito", "01063695-v", "07186148-n", "request_or_message"),
}
REVIEWS = Path(__file__).with_name("r9-lexical.json")


def install(db, reviews):
    db.execute("""create table d427_r9_pos_scope(
        family text references family(id), language text, pos text,
        target_scope text, related_scope text, status text,
        primary key(family,language,pos)) without rowid""")
    db.execute("""create table d427_r9_dictionary_review(
        family text references family(id), language text, lemma text,
        target_scope text, url text, sha256 text, entry_no integer, sense_no integer,
        status text, note text, additional_source text, primary key(family,language,lemma,sha256,entry_no,sense_no)
    ) without rowid""")

    families = {}
    for root, (donor, verb_scope, noun_scope, noun_status) in SCOPES.items():
        family = f"candidate:la:{donor}:PWN30:{verb_scope}"
        if db.execute("select form from family where id=?", (family,)).fetchone() != (root,):
            raise ValueError(f"Missing r8 family {family}")
        families[root] = family
        for language in LANGUAGES:
            db.execute("insert into d427_r9_pos_scope values(?,?,?,?,?,?)",
                       (family, language, "v", verb_scope, None, "applicable_frequency_at_scope_pending"))
            db.execute("insert into d427_r9_pos_scope values(?,?,?,?,?,?)",
                       (family, language, "n", verb_scope, noun_scope, noun_status))

    for row in reviews:
        family = families[row["root"]]
        verb_scope = SCOPES[row["root"]][1]
        db.execute("insert into d427_r9_dictionary_review values(?,?,?,?,?,?,?,?,?,?,?)",
                   (family, row["lang"], row["word"], verb_scope, row["source"], row["sha256"],
                    row["entry"], row["sense"], row["state"], row["note"], row["additional_source"]))


def run(path):
    with open(path, "rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != BASE:
            raise ValueError("Expected the pinned D427 r8 database")
    with sqlite3.connect(path) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        install(db, json.loads(REVIEWS.read_text(encoding="utf-8")))
        if db.execute("pragma quick_check").fetchone() != ("ok",):
            raise ValueError("SQLite quick check failed")


if __name__ == "__main__":
    run(sys.argv[1])

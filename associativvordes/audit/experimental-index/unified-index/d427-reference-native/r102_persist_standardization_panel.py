"""Install the expanded diagnostic on a verified copy of the full R101 database."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

from r102_pil_pel_panel import build

BASE = "1019ee16c169e062c09882b92bf2d4fb15862ab731e9d09a21355ab3b58dc792"


def insert_panel(db, panel):
    (family,), = db.execute("""select family from selection_standardization_panel
        where id='r101:pil_vowel' and final_form_update=0""").fetchall()
    if db.execute("select form from family where id=?",(family,)).fetchone() != ("pil",):
        raise ValueError("Unexpected name of the established family")
    key = "r102:pil_vowel"
    payload = panel["result"]
    db.execute("insert into selection_standardization_panel values(?,?,?,?,?,?,?,?,0)",(
        key,family,"p_V_l",'["i","e"]',"85fdbbb6c8a9a4b04444084a440f24740bc59da3",
        panel["panel_scope"],payload["winner"],json.dumps(payload,ensure_ascii=False,sort_keys=True)
    ))
    db.executemany("insert into selection_standardization_lemma values(?,?,?,?,?,?)",(
        (key,row["l"],row["lemma"],json.dumps(row["pronunciations"],ensure_ascii=False),
         json.dumps(row["IPM"],ensure_ascii=False,sort_keys=True),row["source"]) for row in panel["lemmas"]
    ))


def run(source, destination):
    with source.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest() != BASE:
            raise ValueError("Expected the pinned R101 SQLite database")
    with source.open("rb") as incoming, destination.open("xb") as outgoing:
        shutil.copyfileobj(incoming,outgoing)
    with sqlite3.connect(destination) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        insert_panel(db,build())
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))

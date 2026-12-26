"""Export the D427 r9 project data as a standalone SQLite supplement."""
import json
from pathlib import Path
import sqlite3
import sys

from r9_scoped import BASE, REVIEWS, SCOPES, install


def export(path):
    with open(path, "xb"):
        pass
    with sqlite3.connect(path) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        db.execute("create table family(id text primary key, form text not null) without rowid")
        for form, (donor, scope, *_unused) in SCOPES.items():
            db.execute("insert into family values(?,?)", (f"candidate:la:{donor}:PWN30:{scope}", form))
        install(db, json.loads(REVIEWS.read_text(encoding="utf-8")))
        db.execute("create table provenance(key text primary key,value text not null) without rowid")
        db.executemany("insert into provenance values(?,?)", [
            ("artifact", "D427 r9 project supplement"),
            ("baseline_r8_sqlite_sha256", BASE),
            ("baseline_r8_git", "a861901405cfba7fde5f9acea2ecc5ca2f195306"),
        ])
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    export(Path(sys.argv[1]))

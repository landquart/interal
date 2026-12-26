"""Rebuild D424 r9: python build_r9.py <r8 ZIP> <new ZIP>."""
import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import zipfile

BASE = "bf7ae1ed96644a5b018f01e22e37242e269537417f51ec3afc15bec712a303b5"
# ID, lemma, corpus, sense, kind of evidence, dictionary entry, finding
REVIEWS = [
    (95, "corps", "FMC", "05216365-n", "origin_and_sense", "https://www.cnrtl.fr/etymologie/corps",
     "TLFi A.1.a and etymology: physical organism from Latin corpus. Modern pronunciation /kɔʁ/ lacks final /p/. Record origin separately from formal admissibility."),
    (459, "main", "FMC", "05564590-n", "origin_and_sense", "https://www.cnrtl.fr/etymologie/main",
     "TLFi A and etymology: anatomical hand from Latin manus. Current /mɛ̃/ requires a separate formal ruling for manu."),
    (468, "mano", "INC", "05564590-n", "scoped_primary_noun", "https://www.treccani.it/vocabolario/mano/",
     "Treccani mano, etymological header and sense 1: anatomical hand, Latin manus. Native paradigm mano/mani retains man- with nominal inflection and no extra lexical formative."),
    (681, "pied", "FMC", "05563266-n", "origin_and_sense", "https://www.cnrtl.fr/etymologie/pied",
     "TLFi I.A.1.a and etymology: anatomical foot from Latin pedem. The written d is silent in /pje/. Formal admissibility requires a French-specific ruling."),
    (707, "poser", "FMC", "01494310-v", "direct_etymon_rejected", "https://www.cnrtl.fr/etymologie/poser",
     "TLFi A.2.a and etymology: in the placement sense the form continues pausare, with semantic influence of ponere. Reject only direct formal descent from ponere.")
]


def build(source, destination):
    with zipfile.ZipFile(source) as archive:
        data = archive.read("d424-index.sqlite")
    if hashlib.sha256(data).hexdigest() != BASE:
        raise ValueError("Expected the pinned D424 r8 database")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "d424-index.sqlite"
        path.write_bytes(data)
        db = sqlite3.connect(path)
        db.execute("pragma foreign_keys=on")
        with db:
            db.execute("""create table dictionary_route_review(
                id integer references candidate(id), corpus text, scope text,
                kind text, source_url text, finding text, primary key(id,corpus,scope))""")
            for key, lemma, corpus, scope, kind, url, finding in REVIEWS:
                panel = db.execute("""select distinct c.family, c.lang from candidate c
                    join sense_frequency s using(id) where c.id=? and c.lemma=?
                    and s.corpus=? and s.target_scope=? and s.passes_lower=1
                    and s.lower_ipm>=s.min_ipm""", (key, lemma, corpus, scope)).fetchall()
                if len(panel) != 1:
                    raise ValueError(f"Missing scoped corpus panel for {lemma}")
                db.execute("insert into dictionary_route_review values(?,?,?,?,?,?)",
                           (key, corpus, scope, kind, url, finding))
                if kind == "scoped_primary_noun":
                    db.execute("insert into reading_status values(?,?,?,?,?,?,?)", (
                        key, scope, "manus", "man", finding + " " + url,
                        "reading_supported__not_a_chain_decision", corpus))
                    db.execute("""update primary_key_status set verdict='supported_scoped_reading',
                        missing_or_proven='See reading_status, dictionary_route_review and same-scope sense_frequency.'
                        where id=?""", (key,))
                elif kind == "direct_etymon_rejected":
                    db.execute("update primary_key_status set missing_or_proven=? where id=?",
                               (finding + " See dictionary_route_review.", key))
            db.execute("insert into provenance values('r9_input_sqlite_sha256',?)", (BASE,))
        if db.execute("pragma integrity_check").fetchall() != [('ok',)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("Database integrity check failed")
        db.close()
        with zipfile.ZipFile(destination, 'x') as output:
            info = zipfile.ZipInfo(path.name, (2026, 12, 26, 0, 0, 0))
            info.compress_type = zipfile.ZIP_LZMA
            output.writestr(info, path.read_bytes())


if __name__ == "__main__":
    build(*sys.argv[1:])

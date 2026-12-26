"""Install the five D427 English corpus floors on a new copy of the public supplement."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

BASE = "86944091759503f045008083183066937680b032199b5dbe202d9790d9b3c556"


def build(source, destination):
    before = source.read_bytes()
    if hashlib.sha256(before).hexdigest() != BASE:
        raise ValueError("Expected the pinned D427 public r9 supplement")
    receipt = json.loads(Path(__file__).with_name("emc-r10-receipt.json").read_bytes())
    losses = receipt["max_removed_documents_by_genre"]
    total = receipt["corpus_tokens"]
    with destination.open("xb") as target:
        target.write(before)
    with sqlite3.connect(destination) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        db.execute("""create table d427_r10_corpus_floor(
            family text references family(id), language text, lemma text, pos text,
            target_scope text, corpus text, corpus_tokens integer, confirmed_minimum integer,
            lower_ipm real, threshold_ipm real, passes integer,
            primary key(family,language,lemma,pos,target_scope,corpus)) without rowid""")
        db.execute("""create table d427_r10_corpus_witness(
            family text references family(id), lemma text, target_scope text, genre text,
            document text, unicode_offset integer,
            primary key(family,lemma,target_scope,document)) without rowid""")
        for entry in receipt["rows"]:
            word, scope = entry["lemma"], entry["scope"]
            (family,), = db.execute("""select family from d427_r9_dictionary_review
                where language='en' and lemma=? and target_scope=? and status='same_scope'""",
                (word, scope)).fetchall()
            counts = Counter(address[0] for address in entry["addresses"])
            floor = sum(max(0, count - losses.get(genre, 0)) for genre, count in counts.items())
            ipm = floor * 1_000_000 / total
            threshold = entry["threshold_ipm"]
            if counts != entry["witnesses_by_genre"] or (floor, ipm, ipm >= threshold) != (
                    entry["proven_minimum_tokens"], entry["lower_ipm"], entry["passes_threshold"]):
                raise ValueError(f"Inconsistent receipt for {word}")
            db.execute("insert into d427_r10_corpus_floor values(?,?,?,?,?,?,?,?,?,?,?)",
                       (family, "en", word, "v", scope, receipt["corpus"], total, floor,
                        ipm, threshold, ipm >= threshold))
            db.executemany("insert into d427_r10_corpus_witness values(?,?,?,?,?,?)",
                           ((family, word, scope, *address) for address in entry["addresses"]))
        db.executemany("insert into provenance values(?,?)", [
            ("corpus_r10_stage1_archive_sha256", receipt["stage1_archive_sha256"]),
            ("corpus_r10_stage2_manifest_sha256", receipt["stage2_manifest_sha256"]),
        ])
        if db.execute("pragma integrity_check").fetchall() != [("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("SQLite validation failed")


if __name__ == "__main__":
    build(*(Path(arg) for arg in sys.argv[1:]))

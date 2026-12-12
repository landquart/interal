from __future__ import annotations

"""Recover explicit Lexique 3.83 book-table zeroes from D344 line proofs.

Only exact printed zeroes: neither a missing row, a guessed spelling, an old
edition nor an interval by itself is evidence for a measured zero.
"""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import sqlite3

from observations import DIR, canonical as encode, need, sha


SOURCE_ID = "fr/lexique383.livres.lemma.cleaned_ipm6.json"
TABLE_SHA = "c8fde28c6ba2d1c77b85ef58d0a84f0914616e13fea706c080d8a16685464671"
RAW_SHA = "637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
EVIDENCE = DIR / "lexique383-book-heads.json"
DIGEST = "da34b16b3f3b047e8425e95d1fc7859f4b5488820011c11412a4810cb6cbb9dd"
STATUS = "lexique383_explicit_published_head_zero"
SCOPE = "original_complete_lemma_aggregate_upper_for_omitted_approved_spelling_not_lexeme_or_sense_point"


def extract(native, parent):
    """Regenerate the small numerical witness from a pinned, original full TSV."""
    need(sha(native) == RAW_SHA, "wrong edition of Lexique")
    records = parent.execute("select word,evidence from ipm_lexeme_source where source_id=? "
                             "and state='bounded_interval' and ipm_lower=0 and ipm_upper in (0.01,0.02)",
                             (SOURCE_ID,))
    heads = {w for w, raw in records if any(t.get("scope") == SCOPE for t in json.loads(raw)["proofs"])}
    out = {}
    total = 0
    positive_step = None
    with native.open("rb") as stream:
        header = next(stream).decode().split("\t")
        need([header[i] for i in [2,3,7,9]] == ["lemme","cgram","freqlemlivres","freqlivres"], "columns")
        for line, raw in enumerate(stream, 2):
            total += 1
            r = raw.decode().split("\t")
            # Full inventory check, not an extrapolation from corpus size.
            for field in (r[7], r[9]):
                need(field != "" and float(field) >= 0, "missing or negative book observation")
                if float(field) > 0:
                    positive_step = min(float(field), positive_step or float(field))
            if r[2] in heads or r[0] in heads:
                need(r[7] == r[9] == "0.00", "nonzero head or spelling in target inventory")
            if r[2] in heads or (r[2] == "hydrater" and "hydrate" in heads):
                # D344 also pins the verb at the homographic surface hydrate;
                # preserve it as a disjoint cross-check, not an assigned sense.
                out[str(line)] = [r[2],r[3],r[7],r[9],hashlib.sha256(raw).hexdigest()]
    need((total, positive_step, len(heads), len(out)) == (142694, 0.07, 163, 227), "inventory does not match")
    return dict(schema="lexique-383-book-table-witness/1", source=SOURCE_ID, native_sha256=RAW_SHA,
                publisher="Lexique 3.83, New et al., https://www.lexique.org/databases/Lexique383/",
                licence="Numerical extract, CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/",
                native_rows=total, minimum_positive_published_book_IPM=positive_step,
                columns=["lemme","cgram","freqlemlivres","freqlivres","sha256_including_line_ending"],
                native_lines=out)


def validate_head(word, i, ev, limit, rows):
    need(not ev.get("conflicts") and limit in (.01,.02), "not an eligible bounded spelling")
    proofs = [p for p in ev["proofs"] if p.get("scope") == SCOPE]
    need(len(proofs) == 1, "no complete native lemma aggregate")
    p = proofs[0]
    need((p["word"],p["lexeme"],p["source"],p["raw_sha256"],p["source_sha256"]) ==
         (word,i,SOURCE_ID,RAW_SHA,TABLE_SHA), "native proof identity")
    need(p["IPM"] == [0,limit] and p["approved_spelling_rows"] == [], "parent observation drift")
    lines, exact = [], set()
    for head, pos, _, rate, n, digest in p["raw_loci"]:
        need(rate == "0.00" and rows.get(str(n)) == [head,pos,"0.00","0.00",digest],
             "missing, nonzero or mismatched native book row")
        lines.append(n)
        if head == word:
            exact.add(n)
        else:
            need((word,head,pos) == ("hydrate","hydrater","VER"), "unexpected second head")
    inventory = {int(n) for n,r in rows.items() if r[0] == word}
    need(exact and exact == inventory and len(lines) == len(set(lines)), "native coverage or alias")
    return dict(lexeme=i, word=word, source=SOURCE_ID, IPM=[0,0], status=STATUS, head_lines=sorted(exact),
                checked_lines=sorted(lines), native_sha256=RAW_SHA, witness_sha256=DIGEST,
                parent_proof=p["evidence_id"], prior_IPM=[0,limit], sense_IPM_certified=False,
                scope="recorded published book lemma; no claim of absence in any other corpus or spelling")


def apply(c, out, history):
    need(sha(EVIDENCE) == DIGEST, "wrong native book proof")
    body = EVIDENCE.read_bytes()
    rows = json.loads(body)["native_lines"]
    (out / EVIDENCE.name).write_bytes(body)
    targets = c.execute("select word,lexeme_id,ipm_upper,evidence from ipm_lexeme_source "
                        "where source_id=? and ipm_lower=0 and ipm_upper in (0.01,0.02) "
                        "and lexical_point_ipm is null and observed_spelling_ipm is null and state='bounded_interval' "
                        "order by lexeme_id", (SOURCE_ID,)).fetchall()
    witnesses = {i:validate_head(w,i,json.loads(raw),cap,rows) for w,i,cap,raw in targets}
    heads = {p["word"]:p["head_lines"] for p in witnesses.values()}
    need((len(witnesses),len(heads)) == (197,163), "exact native head census")
    need({str(n) for p in witnesses.values() for n in p["checked_lines"]} == set(rows), "unused native rows")
    c.execute("create table lexique383_verified_head(lexeme_id text primary key references ipm_lexeme(id),"
              "word text not null,payload text not null) without rowid")
    c.executemany("insert into lexique383_verified_head values (?,?,?)",
                  ((i,p["word"],encode(p)) for i,p in witnesses.items()))
    history(c, "ipm_source", "id=?", (SOURCE_ID,))
    src = json.loads(c.execute("select payload from ipm_source where id=? and sha256=?",
                               (SOURCE_ID,TABLE_SHA)).fetchone()[0])
    src["same_edition_observations"] = dict(native_sha256=RAW_SHA, witness_sha256=DIGEST,
                                          heads=len(heads), slots=len(targets), state=STATUS)
    c.execute("update ipm_source set payload=? where id=?", (encode(src),SOURCE_ID))
    history(c, "ipm_spelling", "source_id=? and word in (select word from lexique383_verified_head)", (SOURCE_ID,))
    for table in ("ipm_lexeme_source","stage643_ipm_rescan","stage643_membership_ipm"):
        history(c, table, "source_id=? and lexeme_id in (select lexeme_id from lexique383_verified_head)", (SOURCE_ID,))
    for word, lines in sorted(heads.items()):
        spell = dict(IPM=[0,0],state=STATUS,observed_exact_spelling_IPM=0,
                     exact_rows=[dict(head=word,lines=lines,witness_sha256=DIGEST)],variant_rows=[])
        args = (encode(spell),SOURCE_ID,word)
        updated = c.execute("update ipm_spelling set observed_ipm=0,lower_ipm=0,upper_ipm=0,state=?,payload=? "
                            "where source_id=? and word=? and observed_ipm is null", (STATUS,*args))
        need(updated.rowcount==1, "spelling mismatch")
        c.execute("update stage643_ipm_rescan set payload=? where source_id=? and lexeme_id in "
                  "(select lexeme_id from lexique383_verified_head where word=?)", args)
    for i,p in witnesses.items():
        note = encode(dict(IPM=[0,0],proofs=[p],conflicts=[],frequency_revision=STATUS,
                           spelling_state=STATUS,sense_IPM_certified=False))
        c.execute("update ipm_lexeme_source set ipm_upper=0,lexical_point_ipm=0,observed_spelling_ipm=0,"
                  "state=?,evidence=? where source_id=? and lexeme_id=?", (STATUS,note,SOURCE_ID,i))
        c.execute("update stage643_membership_ipm set ipm_upper=0,lexical_point_ipm=0,observed_spelling_ipm=0,"
                  "state=? where source_id=? and lexeme_id=?", (STATUS,SOURCE_ID,i))
    return witnesses


if __name__ == "__main__":
    import sys
    db = sqlite3.connect(Path(sys.argv[2]).resolve().as_uri() + "?immutable=1&mode=ro", uri=True)
    print(encode(extract(Path(sys.argv[1]), db)))

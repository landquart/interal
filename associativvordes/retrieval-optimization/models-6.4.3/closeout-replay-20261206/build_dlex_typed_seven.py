"""Reconcile seven fully verified original dlex v2 adjective lemmas to current exact lexical identities."""
from argparse import ArgumentParser
import csv
from decimal import Decimal, ROUND_HALF_UP
import gzip
import json
from pathlib import Path
import sqlite3

from apply_dlex_typed_subset import ADJ, DEN, LEM, POS_CRC, POS_ROWS, POS_SHA, POS_SIZE, PUB, SRC, UNIT, digest, parse_ipm

RAW_PIN="7d9f5c28998ad7eda7798a9801c3696df0c03dfe6337de1de81846253a05641b"
DE="3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"
EN="e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520"
CASES={
 "ferromagnetisch":("et11:lexeme:4120","ferromagnetisch",None,68890,9,"7053bfa74ab515a44d594e1950b1f36b206eab67374d12e5669954c990cd2d3d"),
 "heterotroph":("et11:lexeme:5334","heterotroph",1298968,2565,28,"21b4f7746fc5fab1f4789387c1d1876aadc22b0ef7107c56300c6980835be6d0"),
 "heterozygot":("et11:lexeme:5333","heterozygot",74138,34919,82,"bced644bb9317f56ed03ead99afc9326e4618f9046059dfb5de3c70ed5306638"),
 "indigniert":("et11:lexeme:3775","indigniert",13123,208841,36,"14f72e5853a213564ba3e04ab6ecd7ba2d54d129d02f7e0d2ecb6043db6b1f04"),
 "juridisch":("et11:lexeme:5737","juridisch",78485,None,80,"1f5fe61577dbd74b3ca25fd984dcdf3ea79e2899771a6481d547008a2ea6950a"),
 "körperbetont":("s642:lexeme:50cbcd7c481d9b00d88aa8b2d205163ad57d7fa20cfe75a7daf0b5fe68f8e87d","koerperbetont",1207659,None,2,"49c927ecfa213019217ee7b9c418e89dffd3100cd66f55d4bf9115e1d9797e1a"),
 "ridikül":("et11:lexeme:10032","ridikuel",101054,251063,27,"dfcff07df2f15d476ff2d787195a85ad6d39ed734633622a834dd696e12f262f"),
}

def run(a):
    assert digest(a.raw)==RAW_PIN and digest(a.lemma)==LEM
    with gzip.open(a.raw,"rt") as f:raw=json.load(f)
    assert (raw["sha256"],raw["uncompressed_bytes"],raw["lines"],raw["crc32"],raw["compressed_sha256"]) == (
        POS_SHA,POS_SIZE,POS_ROWS,"0x"+POS_CRC,"05d6616a5fac3334c7f507673c5e0a4b32b15cf20971596760612c5299929f3f")
    heads = {"de":json.loads(a.de.read_text()),"en":json.loads(a.en.read_text())}
    assert (heads["de"]["sha256"],heads["en"]["sha256"])==(DE,EN)
    original={w:[] for w in CASES}
    with a.lemma.open(encoding="utf-8-sig",newline="") as f:
        for i,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            w=r["lem_cit"]
            if w.casefold() in original:
                original[w.casefold()].append([i,w,int(r["lem_freq_abs"]),r["lem_freq_nor"]])
    assert i==1818746
    c=sqlite3.connect(a.index.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    records = []
    for w,(ident,editorial_slug,native_line,english_line,total,editorial_sha) in CASES.items():
        literal,=original[w]
        assert literal[1:3]==[w,total] and raw["raw_lemma_counts"][w]==total
        tagged=raw["selected_rows"][w]
        assert all(t[3] in ADJ for t in tagged)
        refs = []
        for edition,line in (("de",native_line),("en",english_line)):
            q=heads[edition]["entries"][w]
            r=[x for x in q if x["word"]==w and x["pos"]=="adj" and any(g and not form and not alt for _,g,form,alt in x["senses"])]
            assert [x["line"] for x in r]==([line] if line is not None else [])
            refs.extend(dict(x,edition_sha256=heads[edition]["sha256"],edition=edition) for x in q)
        assert any(z["word"]==w and z["pos"]=="adj" for z in refs)
        p,=c.execute("select payload from ipm_lexeme where id=? and word=? and language='de'",(ident,w)).fetchone()
        old=json.loads(p)["IPM"][SRC]
        items=c.execute("select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? order by m.id",(ident,)).fetchall()
        assert len(items)==(2 if w=="körperbetont" else 1)
        if w=="körperbetont":
            loci=[json.loads(c.execute("select payload from intake_identity where id=?",(x[0],)).fetchone()[0]) for x in items]
            assert {r["pos"] for r in loci}=={"adj"} and len({r["lexical_head_id"] for r in loci})==1
            assert {tuple(row[:3]) for r in loci for row in r["source_loci"]}=={("de",DE,native_line)}
            assert {row[4] for r in loci for row in r["source_loci"]}=={0,1}
        ipm=float((total*1000000/DEN).quantize(UNIT,rounding=ROUND_HALF_UP))
        assert old==[0,ipm]
        v=dict(word=w,lexeme=ident,raw_lemma_line=literal,raw_typed_rows=tagged,source_IPM=[ipm,ipm],
               fixed_bindings=[list(x[:4]) for x in items],source_bound_previous=old,
               archive_model_anchor_glosses=[json.loads(x[4]).get("gloss") for x in items],
               lexical_identity_bridge={"frozen_recipient_heads":refs,
                  "duden":"https://www.duden.de/rechtschreibung/"+editorial_slug,
                  "duden_response_sha256_from_independent_check":editorial_sha,
                  "possible_same_lexeme_sense_frequencies_not_allocated":True},
               competing_head_distinguished_by_case_or_pos=True,sense_IPM_certified=False,
               evidence_id="dlexdb-v2-exact-literal-pos:"+ident)
        assert parse_ipm(v)==(ipm,ipm)
        records.append(v)
    out={"schema":"stage643-dlex-typed-adjective-frequency-source/1","raw_packet_sha256":RAW_PIN,
        "corpus":dict(archive_release="https://zenodo.org/records/15264903",lemma_sha256=LEM,pos_sha256=POS_SHA,
        pos_bytes=POS_SIZE,pos_rows=POS_ROWS,pos_crc32=POS_CRC,approved_sha256=PUB,denominator=int(DEN)),"proofs":records}
    a.out.write_bytes(gzip.compress((json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
    print(digest(a.out),len(records),sum(len(x["raw_typed_rows"]) for x in records))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("raw","lemma","de","en","index","out"):
        p.add_argument("--"+x,type=Path,required=True)
    run(p.parse_args())

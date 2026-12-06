"""Apply source-locked archival German lexical frequencies, not sense frequencies."""
from argparse import ArgumentParser
from collections import Counter
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from pathlib import Path
import gzip
import json
import os
import re
import sqlite3
import tempfile

from automatic_frequency import canon, digest, intersect, recalc, dbread

DEN = Decimal(122322977)
UNIT = Decimal("0.000001")
SRC = "de/dlexdb.lemma.cleaned_ipm6.json"
PUB = "250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4"
LEM = "62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2"
POS_SHA = "af283aec1c8c7e2953e4db389d014dfd438211ed7216bd8cfb58ad6b547fae37"
POS_SIZE = 4582863509
POS_ROWS = 2732349
POS_CRC = "4a166c25"
ADJ = {"adja", "adjd"}

def parse_ipm(packet):
    word = packet["word"]
    line, exact_word, total, nor = packet["raw_lemma_line"]
    total_ipm = total * 1000000 / DEN
    if line <= 1 or exact_word != word or total <= 0 or abs(total_ipm - Decimal(nor)) >= UNIT:
        raise ValueError("unreconciled lemma source")
    rows = packet["raw_typed_rows"]
    unique = set()
    for line, form, lemma, tag, count, lemma_total, sha in rows:
        k = (form, lemma, tag)
        if (k in unique or line <= 1 or not form or lemma != word or not tag.islower() or count <= 0
            or lemma_total != total or not re.fullmatch(r"[a-f0-9]{64}", sha)):
            raise ValueError("unreconciled or duplicate tagged lexical source")
        unique.add(k)
    if len({x[0] for x in rows}) != len(rows) or sum(x[4] for x in rows) != total:
        raise ValueError("complete literal lemma rows must equal independent aggregate")
    selected = sum(x[4] for x in rows if x[3] in ADJ)
    if selected <= 0:
        raise ValueError("source has no adjective tokens to attribute")
    all_ipm = total_ipm.quantize(UNIT, rounding=ROUND_HALF_UP)
    if selected == total:
        low = all_ipm
    else:
        low = (selected * 1000000 / DEN).quantize(UNIT, rounding=ROUND_DOWN)
    candidate = (float(low), float(all_ipm))
    if not 0 < candidate[0] <= candidate[1] or list(candidate) != packet["source_IPM"]:
        raise ValueError("derived source bound was not reproduced")
    return candidate

def apply(a):
    if digest(a.delta) != a.delta_sha:
        raise ValueError("delta digest differs")
    if a.out.exists():
        raise FileExistsError(a.out)
    with gzip.open(a.delta, "rt") as f:
        delta = json.load(f)
    if delta["corpus"] != dict(archive_release="https://zenodo.org/records/15264903",
          lemma_sha256=LEM, pos_sha256=POS_SHA, pos_bytes=POS_SIZE, pos_rows=POS_ROWS,
          pos_crc32=POS_CRC, approved_sha256=PUB, denominator=int(DEN)):
        raise ValueError("wrong releases or incomplete checks")
    old=dbread(a.index)
    sources={x:json.loads(p)["lock"] for x,p in old.execute(
        "select id,payload from ipm_source where language='de'")}
    assert sources[SRC]["sha256"] == PUB
    qualified = {}
    catalogue = list(old.execute("select id, word from ipm_lexeme where language='de'"))
    for v in delta["proofs"]:
        ident, word = v["lexeme"], v["word"]
        folded = {(i,w) for i,w in catalogue if w.casefold() == word.casefold()}
        if (ident in qualified or folded != {(ident, word)} or not v["lexical_identity_bridge"]
            or v["sense_IPM_certified"] or not v["competing_head_distinguished_by_case_or_pos"]):
            raise ValueError("ambiguous or protected new frequency assignment")
        witnesses = old.execute(
            "select m.id,m.sense_id,m.family,b.model_id from membership m join binding b on m.id=b.membership_id "
            "where m.lexeme_id=? order by m.id", (ident,)).fetchall()
        if not witnesses or [list(w) for w in witnesses] != v["fixed_bindings"]:
            raise ValueError("the scoped archived bindings changed")
        if old.execute(
            "select 1 from membership m left join residual r on r.id=m.id left join owner_model_resolution o "
            "on o.scope=m.id where m.lexeme_id=? and (r.protected=1 or o.scope is not null)", (ident,)
        ).fetchone():
            raise ValueError("protected evidence is not replaceable")
        bounds = parse_ipm(v)
        observed = old.execute(
            "select observed_ipm from ipm_spelling where source_id=? and language='de' and word=?",
            (SRC,word)).fetchone()
        if observed != (bounds[1],):
            raise ValueError("aggregate source alignment changed")
        qualified[ident] = (v, bounds)
    if not qualified:
        raise ValueError("nothing verified")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    stats, changes = Counter(), []
    with tempfile.TemporaryDirectory(dir=a.out.parent, prefix=".dlex-typed-") as work:
        scratch = Path(work)/"index.sqlite"
        c = sqlite3.connect(scratch)
        old.backup(c)
        c.execute("pragma foreign_keys=on")
        with c:
            for i,(r,bounds) in sorted(qualified.items()):
                lo,hi,p=c.execute("select F_lower,F_upper,payload from ipm_lexeme where id=?",(i,)).fetchone()
                v=json.loads(p)
                if v["conflicts"]:
                    raise ValueError("unresolved earlier frequency conflict")
                already={a.get("evidence_id"):a for a in v["source_evidence"] if a.get("evidence_id")}
                eid=r["evidence_id"]
                if eid in already:
                    if already[eid]!=r:
                        raise ValueError("source evidence changed under same identifier")
                    stats["already_applied"]+=1
                    continue
                z=intersect(v["IPM"][SRC],bounds)
                if v["IPM"][SRC]!=r["source_bound_previous"] or z is None or z[0] <= v["IPM"][SRC][0]:
                    raise ValueError("proof must raise the exact lexical lower bound without contradiction")
                v["IPM"][SRC]=z
                v["source_evidence"].append(r)
                oldp, point=c.execute("select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,SRC)).fetchone()
                meta=json.loads(oldp)
                if point is not None or meta["sense_IPM_certified"]:
                    raise ValueError("existing exact point or sense observation is not replaceable")
                meta["proofs"].append(r)
                point=z[0] if z[0]==z[1] else None
                if point is not None and bounds[0]!=bounds[1]:
                    raise ValueError("a partial POS subset cannot certify a point")
                state="verified_point" if point is not None else "verified_exact_typed_lexical_floor"
                c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?",
                          (*z,point,state,canon(meta),i,SRC))
                was=v["typed_frequency"]
                v["source_F"],v["categories"]=recalc(sources,v["IPM"])
                v["F"]=v["source_F"]
                for _, lim in v["legacy_F_constraints"]:
                    v["F"]=intersect(v["F"],lim)
                    if v["F"] is None:
                        raise ValueError("current same-lexeme floor and preserved bounds are incompatible")
                v["typed_frequency"]=True
                assert v["F"][0]>=lo-1e-10 and v["F"][1]<=hi+1e-10
                c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?",(*v["F"],canon(v),i))
                c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)",(*v["F"],i))
                stats["lexemes"]+=1
                stats["newly_typed_lexemes"]+=not was
                stats["new_lexical_points" if point is not None else "new_lexical_floors"]+=1
                changes.append({"lexeme":i,"word":r["word"],"before_F":[lo,hi],"after_F":v["F"],"source_IPM":z})
        assert c.execute("pragma integrity_check").fetchall()==[("ok",)]
        assert not c.execute("pragma foreign_key_check").fetchall()
        for table in ("membership","lexical_identity","residual","owner_model_resolution","ipm_spelling","ipm_source"):
            q="select * from "+table+" order by 1,2"
            assert c.execute(q).fetchall()==old.execute(q).fetchall(),table
        assert c.execute("select membership_id,model_id from binding order by 1,2").fetchall()==old.execute("select membership_id,model_id from binding order by 1,2").fetchall()
        c.close();old.close();os.replace(scratch,a.out)
    report=dict(schema="stage643-dlex-typed-adjective-frequency/1",input_index_sha256=digest(a.index),
        delta_sha256=a.delta_sha,output_sha256=digest(a.out),membership_changes=0,model_binding_changes=0,
        protected_changes=0,counts=dict(stats),lexeme_changes=changes)
    a.out.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report["counts"],sort_keys=True))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("index","delta","out"):
        p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--delta-sha",required=True)
    apply(p.parse_args())

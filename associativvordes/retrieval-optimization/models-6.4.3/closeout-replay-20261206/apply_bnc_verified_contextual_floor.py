"""Install a source-locked lower bound from named BNC document/POS observations."""
from argparse import ArgumentParser
from decimal import Decimal, ROUND_DOWN
from pathlib import Path
import json
import os
import sqlite3
import tempfile

from automatic_frequency import canon, digest, intersect, recalc, dbread

DEN = Decimal(95796123)
SRC = "en/bnc-clean2.lemmatized_spacy_ipm6.json"
SOURCE_SHA="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
DOCUMENT_LEDGER="c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040"
XML="5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5"

def apply(args):
    if digest(args.delta)!=args.delta_sha:
        raise ValueError("reviewed document support changed")
    x=json.loads(args.delta.read_text())
    if (x["language"]!="en" or x["source"]!=SRC or x["source_sha256"]!=SOURCE_SHA
        or x["document_ledger_sha256"]!=DOCUMENT_LEDGER or x["official_XML_archive_sha256"]!=XML
        or x["scope"]!="verified_lexeme_not_sense" or x["sense_IPM_certified"] or x["outside_horizon_changed"]):
        raise ValueError("unapproved BNC source or intended scope")
    lo,hi=x["IPM"]
    q=x["safe_loci"]
    assert len({(r[0],r[1],r[2]) for r in q})==len(q)
    allowed={w for _,w,_ in x["exact_raw_whole_head_contributors"]}
    assert len({(doc, native_offset) for doc,_,_,_,_,locs in q for native_offset in locs})==sum(len(r[-1]) for r in q)
    if any((w not in allowed or not 0<valid<=total or len(native_rows)!=valid or orig_id<1)
           for _,w,orig_id,valid,total,native_rows in q):
        raise ValueError("non-exact noun document locator")
    c=sum(r[3] for r in q)
    if c!=x["strict_lower_bound_typed_count"] or (Decimal(c)*1000000/DEN).quantize(Decimal(".000001"),rounding=ROUND_DOWN)!=Decimal(str(lo)):
        raise ValueError("document POS lower-bound count does not reproduce")
    if not lo<hi or hi!=x["prior_IPM"][1]:
        raise ValueError("must preserve the upper bound")
    old=dbread(args.index)
    i=x["lexeme"];w=x["word"];scope=x["membership_scope"]
    source={j:json.loads(p)["lock"] for j,p in old.execute("select id,payload from ipm_source where language='en'")}
    assert source[SRC]["sha256"]==SOURCE_SHA
    dims=old.execute("select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id=?",(scope,)).fetchone()
    if (dims!=(i,x["sense_locator"],x["family"],"en",w,x["model"])
        or old.execute("select id from residual where id=?",(scope,)).fetchone()
        or old.execute("select id from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall()!=[(i,)]):
        raise ValueError("bound lexical evidence not unique or held")
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent,prefix=".bnc-pos-floor-") as work:
        scratch=Path(work)/"index.sqlite"
        c=sqlite3.connect(scratch)
        old.backup(c); c.execute("pragma foreign_keys=on")
        with c:
            f0,f1,p=c.execute("select F_lower,F_upper,payload from ipm_lexeme where id=?",(i,)).fetchone()
            v=json.loads(p)
            prior=v["IPM"][SRC]
            if prior!=x["prior_IPM"] or v["conflicts"]:
                raise ValueError("pre-existing exact corpus interval has changed")
            e,pt=c.execute("select evidence,lexical_point_ipm from ipm_lexeme_source where source_id=? and lexeme_id=?",(SRC,i)).fetchone()
            m=json.loads(e)
            if pt is not None or m["sense_IPM_certified"]:
                raise ValueError("pre-existing exact individual frequency cannot be overwritten")
            z=intersect(prior,x["IPM"])
            v["IPM"][SRC]=z
            v["source_evidence"].append(x)
            m["proofs"].append(x)
            c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state='verified_exact_contextual_lexical_floor',evidence=? where lexeme_id=? and source_id=?",(*z,canon(m),i,SRC))
            v["source_F"],v["categories"]=recalc(source,v["IPM"])
            v["F"]=v["source_F"]
            for _,lim in v["legacy_F_constraints"]:
                v["F"]=intersect(v["F"],lim)
                if v["F"] is None:raise ValueError("legacy constraints failed")
            v["typed_frequency"]=True
            assert v["F"][0]>f0 and v["F"][1]<=f1+1e-10
            c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?",(*v["F"],canon(v),i))
            c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)",(*v["F"],i))
        assert c.execute("pragma integrity_check").fetchall()==[("ok",)]
        assert not c.execute("pragma foreign_key_check").fetchall()
        for table in ("membership","lexical_identity","residual","owner_model_resolution","ipm_spelling","ipm_source"):
            q="select * from "+table+" order by 1,2"
            assert c.execute(q).fetchall()==old.execute(q).fetchall()
        assert c.execute("select membership_id,model_id from binding order by 1,2").fetchall()==old.execute("select membership_id,model_id from binding order by 1,2").fetchall()
        c.close();old.close();os.replace(scratch,args.out)
    report={"schema":"stage643-bnc-noun-document-floor/1","input_index_sha256":digest(args.index),
            "delta_sha256":args.delta_sha,"output_sha256":digest(args.out),"membership_changes":0,
            "model_binding_changes":0,"protected_changes":0,"new_positive_points":0,
            "counts":{"new_contextual_lower_bounds":1,"lexemes":1},
            "lexeme_changes":[{"lexeme":i,"word":w,"before_F":[f0,f1],"after_F":v["F"],"source_IPM":z}]}
    args.out.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report["counts"],sort_keys=True))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("index","delta","out"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--delta-sha",required=True)
    apply(p.parse_args())

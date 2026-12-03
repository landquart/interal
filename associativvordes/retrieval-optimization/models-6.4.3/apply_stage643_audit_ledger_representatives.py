"""Replay the scoped audit-ledger extension of the working representative registry."""
from pathlib import Path
from collections import Counter
import json, math, sqlite3
from decimal import Decimal, ROUND_HALF_UP
from register_stage643_working_representatives import NAME as OLD, verify as verify_old
from select_stage643_observed_representatives import read, obj, ALLOWED
from inventory_model_frequency_scopes import digest
from model_frequency_proof_gate import select, bounds
PACKET="stage643-recovered-audit-lexical-frequency-20261203.json"
NAME="stage643-working-representatives-audit-extension-20261203.json"

def derive(w, base=None):
    old=obj(w,OLD); packet=obj(w,PACKET); pins=old["source_digests"]
    if packet["base_sha256"]!=old["base_sha256"] or packet["source_digests"]!=pins:
        raise ValueError("frozen input mismatch")
    reviewed={q["scope"]:q for q in read(w,"integrated-reviewed-bindings",pins["reviewed"])}
    groups={q["model"]:q for q in read(w,"integrated-documented-formation-groups",pins["groups"])}
    delta={x["stable_model"] for x in obj(w,"stage643-independent-editorial-formation-delta-20261203.json")["records"]}
    prior={r["model"]:r for r in old["records"]}
    def eligible(q):
        return q["authority"] in ALLOWED and q["role"]!="base" and not q.get("owner_derivative_rank_exclusion")
    def singleton(k):
        ids=groups[k]["archived_scopes_retained"]
        if len(ids)!=1 or k in delta or prior[k]["working_representative"] or prior[k]["new_competitor_holds"]:return None
        q=reviewed[ids[0]]
        return q if eligible(q) else None
    def rep(q,F):
        return dict(scope=q["scope"],lexeme=q["lexeme"],sense=q["sense"],word=q["word"],first_component=q["documented_first_component"],F=F)
    def score(x):return min(100,100*math.log1p(x)/math.log(301))
    def close(a,b):return math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-12)
    new={}
    for n in packet["records"]:
        k=n["model"];q=singleton(k)
        if q is None or k in new or any(q[x]!=n[x] for x in ("scope","lexeme","sense","word","language","family")) or q["documented_first_component"]!=n["first_component"]:
            raise ValueError("scope or competition drift")
        c=packet["source_config"][q["language"]]
        if n["source_sha256"]!=c["sha"] or n["source_id"]!=c["file"] or n["allocation"]!="lexeme_not_sense":
            raise ValueError("source or allocation mismatch")
        if not n["raw_accepted_rows"] or not all(z["line"]>0 and z["value"]>0 for z in n["raw_accepted_rows"]):raise ValueError("empty corpus proof")
        vals=sum(Decimal(str(z["value"])) for z in n["raw_accepted_rows"])
        ipm=(vals*1000000/Decimal(c["denominator"])).quantize(Decimal("0.000001"),ROUND_HALF_UP) if c["denominator"] else vals
        if not close(float(ipm),n["lexical_lower_IPM"]) or not 0<float(ipm)<=n["source_aggregate_IPM"]:raise ValueError("IPM arithmetic")
        lo=c["weight"]*score(float(ipm)/c["category_sources"])
        if q["frequency_F"]:lo=max(lo,q["frequency_F"][0])
        F=bounds(n["F"])
        if not close(F[0],lo) or (q["frequency_F"] and F[1]>q["frequency_F"][1]+1e-10):raise ValueError("frequency interval mismatch")
        proof=select(k,[dict(scope=q["scope"],lexeme=q["lexeme"],F=list(F),model=k,confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=True,excluded=False)],True)
        if proof["representative_scope"]!=q["scope"]:raise ValueError("no strict documented-subpool selection")
        new[k]=n
    if base is not None:
        if digest(base)!=old["base_sha256"]:raise ValueError("base changed")
        with sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True) as db:
            for n in new.values():
                if db.execute("select split from archival_diagnostic where id=?",(n["scope"],)).fetchall()!=[("development",)]:raise ValueError("protected scope")
                p=json.loads(db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(n["language"],n["word"])).fetchone()[0])
                c=packet["source_config"][n["language"]]
                if not close(p["categories"][c["category"]]["weight"],c["weight"]) or len(p["categories"][c["category"]]["sourceIds"])!=c["category_sources"]:raise ValueError("weight drift")
                obs=next(x for x in p["observations"] if x["source"]==c["file"])
                if not any(x["rank"]==n["source_rank"] and close(x["ipm"],n["source_aggregate_IPM"]) and (x["spelling"]==n["word"] or (n["language"]=="de" and x["spelling"]==n["word"].lower())) for x in obs["hits"]):raise ValueError("source rank or IPM drift")
                if n["F"][1]>p["F"][1]+1e-10:raise ValueError("upper bound exceeds spelling cap")
    out=[]
    for r in old["records"]:
        k=r["model"];q=singleton(k)
        if k in new:
            n=new[k];out.append({**r,"working_representative":rep(q,n["F"]),"status":"selected_documented_subpool_pending_full_frontier","frequency_evidence":"recovered_approved_source_audit_lexical_floor"})
        elif q is not None:
            out.append({**r,"conditional_representative":rep(q,q["frequency_F"]),"status":"sole_documented_derivative_frequency_not_confirmed"})
        else:out.append(r)
    return out

def verify(w,base=None):
    rows=derive(w,base);p=obj(w,NAME);old=obj(w,OLD)
    if rows!=p["records"]:raise ValueError("registry differs")
    working=sum(r["working_representative"] is not None for r in rows)
    conditional=sum(r.get("conditional_representative") is not None for r in rows)
    stats=dict(models=len(rows),working_representatives=working,conditional_representatives=conditional,unselected=len(rows)-working,without_even_conditional_candidate=len(rows)-working-conditional,new_frequency_certificates=working-old["working_representatives"])
    if any(p[k]!=v for k,v in stats.items()):raise ValueError("registry counts differ")
    if any(r["global_representative_certified"] for r in rows):raise ValueError("global promotion prohibited")
    return stats

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path)
    a=parser.parse_args()
    print(json.dumps(verify(Path(__file__).parent,a.base),sort_keys=True))

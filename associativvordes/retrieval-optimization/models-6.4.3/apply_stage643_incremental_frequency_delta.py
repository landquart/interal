"""Apply positive typed lexical floors to the current incremental singleton registry."""
from pathlib import Path
from collections import Counter
import json, math, sqlite3
from decimal import Decimal, ROUND_HALF_UP
from integrate_stage643_development_ledger import build, cap_from_base
from select_stage643_observed_representatives import obj
from inventory_model_frequency_scopes import digest
from apply_stage643_audit_ledger_representatives import PACKET as PRIOR
from model_frequency_proof_gate import select, bounds
PACKET="stage643-incremental-singleton-frequency-20261203.json"

def derive(w,base=None):
    stats,models,groups=build(w,base)
    p=obj(w,PACKET);old=obj(w,PRIOR)
    if any(p[k]!=old[k] for k in ("base_sha256","source_config","archive_sha256","accepted_rows","reconstructed_rows")) or p["raw_output_comparison_mismatches"]!=0:raise ValueError("source replay drift")
    by={r["model"]:r for r in models};new={};scope_to_F={}
    def close(a,b):return math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-12)
    def score(x):return 100 if x is None else min(100,100*math.log1p(x)/math.log(301))
    db=None
    try:
        if base is not None:
            if digest(base)!=p["base_sha256"]:raise ValueError("base changed")
            db=sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True)
        for n in p["records"]:
            k=n["model"];r=by[k];q=r.get("conditional_representative")
            if not q or r["working_representative"] or k in new or n["scope"] in scope_to_F or q["F"] is not None:raise ValueError("not a unique unresolved nominee")
            if any(n[x]!=q[x] for x in ("scope","lexeme","sense","word","first_component")) or any(n[x]!=r[x] for x in ("family","language")):raise ValueError("identity drift")
            c=p["source_config"][r["language"]]
            if n["source_sha256"]!=c["sha"] or n["source_id"]!=c["file"] or n["allocation"]!="lexeme_not_sense" or not n["membership_unchanged"] or n["global_representative_certified"]:raise ValueError("scope or source drift")
            if not n["raw_accepted_rows"] or not all(z["line"]>0 and z["value"]>0 for z in n["raw_accepted_rows"]):raise ValueError("missing source rows")
            vals=sum(Decimal(str(z["value"])) for z in n["raw_accepted_rows"])
            ipm=(vals*1000000/Decimal(c["denominator"])).quantize(Decimal("0.000001"),ROUND_HALF_UP) if c["denominator"] else vals
            if not close(float(ipm),n["lexical_lower_IPM"]) or not 0<float(ipm)<=n["source_aggregate_IPM"]:raise ValueError("IPM arithmetic")
            F=bounds(n["F"]);lo=c["weight"]*score(float(ipm)/c["category_sources"])
            if not close(lo,F[0]):raise ValueError("frequency floor drift")
            if db is not None:
                a=db.execute("select family,language,word,lexeme_id,sense_id,split,payload from archival_diagnostic where id=?",(n["scope"],)).fetchone()
                if not a or a[:6]!=tuple(n[x] for x in ("family","language","word","lexeme","sense"))+("development",) or json.loads(a[-1])["gloss"]!=n["archive_gloss"]:raise ValueError("archival identity drift")
                sp=json.loads(db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(r["language"],n["word"])).fetchone()[0])
                obs={z["source"]:z for z in sp["observations"]};o=obs[c["file"]]
                if not any(z["rank"]==n["source_rank"] and z["spelling"]==n["word"] and close(z["ipm"],n["source_aggregate_IPM"]) for z in o["hits"]):raise ValueError("source row drift")
                if not close(sp["categories"][c["category"]]["weight"],c["weight"]) or len(sp["categories"][c["category"]]["sourceIds"])!=c["category_sources"]:raise ValueError("weight drift")
                hi=0
                for cat in sp["categories"].values():
                    us=[n["source_aggregate_IPM"] if s==c["file"] else obs[s]["upper_IPM"] if all(h["match"]=="exact" for h in obs[s]["hits"]) else None for s in cat["sourceIds"]]
                    hi+=cat["weight"]*score(None if None in us else math.fsum(us)/len(us))
                if not close(F[1],min(100,hi)):raise ValueError("conservative upper drift")
            proof=select(k,[dict(scope=q["scope"],lexeme=q["lexeme"],F=list(F),model=k,confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=True,excluded=False)],True)
            if proof["representative_scope"]!=n["scope"]:raise ValueError("strict selection failed")
            new[k]={**r,"conditional_representative":None,"working_representative":{**q,"F":n["F"]},"status":"selected_documented_subpool_pending_full_frontier","frequency_evidence":"recovered_approved_source_audit_lexical_floor"}
            scope_to_F[n["scope"]]=F
    finally:
        if db is not None:db.close()
    out=[new.get(r["model"],r) for r in models];outgroups=[];closed=0;applied=set()
    for g in groups:
        old_pending=g["scopes_awaiting_typed_frequency_proof"];rm=[s for s in old_pending if s in scope_to_F];applied.update(rm)
        if rm:
            pending=[s for s in old_pending if s not in scope_to_F];status=g["first_actual_blocker"]
            if status=="original_lexeme_frequency_unresolved" and not pending:status="all_archival_admitted_scopes_documented_global_horizon_not_proven";closed+=1
            g={**g,"scopes_awaiting_typed_frequency_proof":pending,"counts":{**g["counts"],"with_first_model_no_exact_F":len(pending)},"first_actual_blocker":status,"additional_frequency_proofs":rm,"outside_observation_counts_are_frozen_baseline":True}
        outgroups.append(g)
    if applied!=scope_to_F.keys():raise ValueError("pending archive scope loss")
    # Keep baseline ceiling/risk fields explicitly labelled rather than inventing a refreshed horizon.
    for g in outgroups:g["priority_bounds_and_outside_counts_are_frozen_baseline"]=True
    result={**stats,"working_representatives":sum(bool(r.get("working_representative")) for r in out),"conditional_representatives":sum(bool(r.get("conditional_representative")) for r in out),"unselected":sum(not r.get("working_representative") for r in out),"without_even_conditional_candidate":sum(not r.get("working_representative") and not r.get("conditional_representative") for r in out),"additional_frequency_certificates":len(new),"additional_frequency_group_transitions":closed,"first_blocker_counts":dict(Counter(g["first_actual_blocker"] for g in outgroups)),"global_representatives_certified":0,"production_changed":False}
    return result,out,outgroups

def materialize(w,out,base=None):
    import gzip,hashlib
    stats,models,groups=derive(w,base);out.mkdir(parents=True,exist_ok=True)
    for name,rows in (("working-model-registry",models),("archived-group-blockers",groups)):
        data="".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in rows).encode()
        target=out/(name+".jsonl.gz");tmp=target.with_suffix(".partial");tmp.write_bytes(gzip.compress(data,mtime=0));tmp.replace(target)
        stats[name+"_sha256"]=hashlib.sha256(data).hexdigest()
    target=out/"receipt.json";tmp=target.with_suffix(".partial");tmp.write_text(json.dumps(stats,sort_keys=True,indent=2)+"\n");tmp.replace(target)
    return stats
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--base",type=Path);parser.add_argument("--out",type=Path)
    a=parser.parse_args();w=Path(__file__).parent
    print(json.dumps(materialize(w,a.out,a.base) if a.out else derive(w,a.base)[0],sort_keys=True))

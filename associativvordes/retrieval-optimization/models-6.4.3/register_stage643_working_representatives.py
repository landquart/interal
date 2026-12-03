"""Materialize working representatives of the current bound models.

Reuse the original strict gate. A working incumbent among documented members
is explicitly distinct from a settled observed frontier and from global proof.
Every bound model has a registry row; unresolved cases remain open.
"""
from pathlib import Path
from collections import Counter
import json,gzip,sqlite3
from inventory_model_frequency_scopes import digest
from model_frequency_proof_gate import select,bounds
from select_stage643_observed_representatives import read,obj,verify as verify_observed,NAME as OBSERVED,ALLOWED

NAME="stage643-working-representatives-registry-20261203.json"

def derive(w):
    packet=obj(w,NAME);pins=packet["source_digests"]
    verify_observed(w)
    settled={q["model"] for q in obj(w,OBSERVED)["records"]}
    ranks={q["model"]:q for q in read(w,"cross-source-model-frontier-ranking",pins["rank"])}
    pri={q["model"]:q for q in read(w,"model-frequency-frontier-priorities",pins["priorities"])}
    reviewed={q["scope"]:q for q in read(w,"integrated-reviewed-bindings",pins["reviewed"])}
    groups=read(w,"integrated-documented-formation-groups",pins["groups"])
    if len(groups)!=len(ranks) or len(groups)!=len(pri) or {q["model"] for q in groups}!=ranks.keys() or ranks.keys()!=pri.keys():raise ValueError("model census drift")
    delta=obj(w,"stage643-independent-editorial-formation-delta-20261203.json")["records"]
    owner=obj(w,"membership-manual-decisions-20261203.json")
    caps={}
    for c in packet["additional_spelling_caps"]:
        k=c["model"];q=reviewed[c["scope"]]
        if (q["documented_model"],q["language"],q["word"])!=(k,c["language"],c["word"]) or not c["no_frequency_allocated"]:raise ValueError("spelling cap crossed scope")
        hi=bounds([0,c["F_spelling_upper"]])[1]
        if hi>=ranks[k]["verified_floor"] or c["scope"] in caps:raise ValueError("cap not strictly lower")
        reasons=pri[k]["frontier_candidates_by_reason"]
        if [c["scope"],c["word"]] not in reasons.get("ceiling_strictly_below_verified_frequency_floor",[]) and [c["scope"],c["word"]] not in reasons.get("reconciled_POS_ceiling_strictly_below_verified_frequency_floor",[]):raise ValueError("cap not supported by frozen frontier")
        caps[c["scope"]]=hi
    def bounded_row(q,k):
        f=q["frequency_F"] or [0,100]
        if q["scope"] in caps:
            hi=min(f[1],caps[q["scope"]])
            if f[0]>hi:raise ValueError("spelling bound contradicts lexical floor")
            f=[f[0],hi]
        return dict(scope=q["scope"],lexeme=q["lexeme"],F=f,model=k,confirmed_membership=q["authority"] in ALLOWED,first_component_proven=True,exact_lexeme_frequency=q["frequency_F"] is not None,excluded=q["authority"] in {"owner_excluded","prior_owner_excluded_or_transferred"} or bool(q.get("owner_derivative_rank_exclusion")))
    out=[];checked=[]
    for g in sorted(groups,key=lambda a:a["model"]):
        k=g["model"];m=ranks[k];floor=m["verified_floor"]
        rep=None;pending=[];status="unresolved_documented_frequency_or_membership"
        baseline_unique=len(g["possible_lexemes"])==1 and not g["open_competitors"] and floor>0
        cap_candidate=any(i in caps for i in g["archived_scopes_retained"])
        if baseline_unique or cap_candidate:
            candidates=[reviewed[i] for i in g["archived_scopes_retained"]]
            if any(q["documented_model"]!=k or q["role"]=="base" for q in candidates):
                raise ValueError("bound subpool identity changed")
            proof=select(k,[bounded_row(q,k) for q in candidates],True)
            if (baseline_unique and proof["representative_lexeme"]!=g["possible_lexemes"][0]) or proof["representative_scope"] is None:raise ValueError("strict subpool proof differs")
            q=reviewed[proof["representative_scope"]]
            if q["authority"] not in ALLOWED or bounds(q["frequency_F"])[0]!=floor:raise ValueError("incumbent frequency changed")
            checked.append(q["scope"])
            ap=pri[k]["frontier_candidates_by_reason"]
            low={i for reason,values in ap.items() if reason.startswith("ceiling_strictly_below") or reason.startswith("reconciled_POS_ceiling") for i,_ in values}
            pending=sorted(x["archive_id"] for x in delta if x["stable_model"]==k and x["archive_id"] not in low)
            if any(x.get("verdict")=="exclude" and x.get("family")==m["family"].split(":")[-1] and x["language"]==m["language"] and q["word"] in x["words"] for x in owner):
                pending.append("new_owner_scope_exclusion")
            if pending:status="hold_new_documented_competitor"
            else:
                status="selected_observed_frontier" if k in settled else "selected_documented_subpool_pending_full_frontier"
                rep=dict(scope=q["scope"],lexeme=q["lexeme"],sense=q["sense"],word=q["word"],first_component=q["documented_first_component"],F=q["frequency_F"])
        out.append(dict(model=k,family=m["family"],language=m["language"],working_representative=rep,status=status,new_competitor_holds=pending,global_representative_certified=False))
    if {r["model"] for r in out if r["status"]=="selected_observed_frontier"}!=settled:raise ValueError("observed subset drift")
    return out,checked

def verify(w,base=None):
    packet=obj(w,NAME);rows,checked=derive(w)
    if rows!=packet["records"]:raise ValueError("working registry differs from strict reconstruction")
    counts=Counter(r["status"] for r in rows)
    calculated=dict(models=len(rows),working_representatives=sum(r["working_representative"] is not None for r in rows),
        observed_frontier_selected=counts["selected_observed_frontier"],documented_subpool_only_selected=counts["selected_documented_subpool_pending_full_frontier"],
        unselected=sum(r["working_representative"] is None for r in rows),new_documented_competitor_holds=counts["hold_new_documented_competitor"],checked_development_scope_incumbents=len(checked))
    if any(packet[k]!=v for k,v in calculated.items()):raise ValueError("registry counts changed")
    if len(checked)!=len(set(checked)):raise ValueError("incumbent occurs twice")
    if base is not None:
        if digest(base)!=packet["base_sha256"]:raise ValueError("frozen base mismatch")
        with sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True) as db:
            for c in packet["additional_spelling_caps"]:
                rows=db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(c["language"],c["word"])).fetchall()
                if len(rows)!=1 or json.loads(rows[0][0])["F"][1]!=c["F_spelling_upper"]:raise ValueError("raw spelling cap replay changed")
                if db.execute("select split from archival_diagnostic where id=?",(c["scope"],)).fetchall()!=[("development",)]:raise ValueError("protected competitor")
            for i in checked:
                result=db.execute("select split from archival_diagnostic where id=?",(i,)).fetchall()
                if result!=[("development",)]:raise ValueError("protected or missing scope")
        calculated["development_partition_rechecked"]=len(checked)
    return calculated

def apply_to_working_groups(w):
    verify(w);packet=obj(w,NAME);idx={r["model"]:r for r in packet["records"]}
    groups=read(w,"integrated-documented-formation-groups",packet["source_digests"]["groups"])
    return [{**g,"working_representative":idx[g["model"]]["working_representative"],"working_rank_status":idx[g["model"]]["status"],"new_competitor_holds":idx[g["model"]]["new_competitor_holds"],"global_representative_certified":False} for g in groups]
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path);parser.add_argument("--out",type=Path)
    a=parser.parse_args();w=Path(__file__).parent
    print(json.dumps(verify(w,a.base),sort_keys=True))
    if a.out:
        raw="".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in apply_to_working_groups(w)).encode()
        tmp=a.out.with_suffix(a.out.suffix+".partial");tmp.write_bytes(gzip.compress(raw,mtime=0));tmp.replace(a.out)

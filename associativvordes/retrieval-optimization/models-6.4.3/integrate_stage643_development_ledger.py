"""Incrementally materialize the frozen development ledger without the missing old overlay.

Input artifacts remain immutable. Every addition must be a pending, previously
admitted, exact development scope. Source evidence and frequency proofs are
separate. No inference of global completeness or production changes.
"""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import gzip, json, sqlite3, math
from model_frequency_proof_gate import select
from select_stage643_observed_representatives import read, obj, ALLOWED
from verify_independent_editorial_formation_delta import load_packet
from apply_stage643_audit_ledger_representatives import verify as verify_frequency, NAME as OLD, PACKET as FREQ
from register_stage643_working_representatives import NAME as OLD0
from inventory_model_frequency_scopes import digest

NAME="stage643-incremental-integrated-development-ledger-20261203.json"
OUTSTANDING="stage643-exclusive-outstanding-evidence"
TRIAGE="stage643-editorial-baseline-source-triage-20261203"

def cap_from_base(p):
    def score(x):return 100 if x is None else min(100,100*math.log1p(x)/math.log(301))
    obs={x["source"]:x for x in p["observations"]}
    vals=[]
    for c in p["categories"].values():
        us=[obs[s]["upper_IPM"] if all(h["match"]=="exact" for h in obs[s]["hits"]) else None for s in c["sourceIds"]]
        vals.append(c["weight"]*score(None if None in us else math.fsum(us)/len(us)))
    return min(100,math.fsum(vals))

def build(w,base=None):
    p=obj(w,NAME);pins=p["source_digests"];old=obj(w,OLD);old0=obj(w,OLD0)
    if p["base_sha256"]!=old["base_sha256"] or any(pins[k]!=v for k,v in old["source_digests"].items()):raise ValueError("base receipt changed")
    verify_frequency(w,base)
    reviewed={x["scope"]:x for x in read(w,"integrated-reviewed-bindings",pins["reviewed"])}
    groups={x["model"]:x for x in read(w,"integrated-documented-formation-groups",pins["groups"])}
    triage={q["scope"]:(g,q) for g in read(w,TRIAGE,pins["triage"]) if not g["contains_uninspected_non_development_scope"] for q in g["pending_development_readings"]}
    archives=read(w,OUTSTANDING,pins["outstanding"])
    pending={i:g for g in archives for i in g["scopes_awaiting_current_formative_proof"]}
    old_forms,_=load_packet(w)
    source={q["archive_id"]:q for q in old_forms}
    extras=p["new_formation_evidence"]
    for q in extras:
        i=q["archive_id"]
        if i in source or i not in triage or i not in pending:raise ValueError("duplicate or unadmitted new formation")
        g,r=triage[i];c=q["source_capture"]
        if (g["family"],g["language"],r["word"],r["archival_POS"])!=(q["family"],q["language"],q["word"],q["POS"]) or len(r["exact_literal_slots"])!=1 or c["exact_recipient_slot"]!=r["exact_literal_slots"][0]:
            raise ValueError("new native slot mismatch")
        if c["archive_sha256"]!=p["additional_source_locks"][c["archive"]] or c["entry"]!="ling64/current-source/target-records.jsonl.gz" or not all(len(c[k])==64 for k in ("record_sha256","raw_article_sha256")) or not c["excerpt"] or c["line"]<=0:
            raise ValueError("missing source locator")
        for t in q["same_first_formation_controls"]:
            d=reviewed[t["scope"]]
            if (d["family"],d["documented_model"],d["documented_first_component"])!=(q["family"],t["model"],t["component"]) or t["model"].split(":",4)[-1]!=q["stable_model"].split(":",4)[-1] or t["component"]!=q["first_component"]:
                raise ValueError("source control drift")
        if not q["decision_reason"] or not q["first_component"] or not q["no_membership_or_frequency_transferred"] or q["production_changed"]:raise ValueError("formation proof not scoped")
        source[i]=q
    binding={x["scope"]:x for x in p["new_bindings"]}
    if len(binding)!=len(p["new_bindings"]) or binding.keys()!=source.keys():raise ValueError("missing or duplicate binding")
    bymodel=defaultdict(list);bypool=defaultdict(list)
    for i,x in binding.items():
        q=source[i];g=pending[i];tg,t=triage[i]
        if i in reviewed or g["old_model"]!=tg["archival_group"] or g["first_actual_blocker"]!="earliest_model_documentation_needed":
            raise ValueError("cannot replace a previous reviewed binding")
        if any(x[a]!=q[b] for a,b in (("family","family"),("language","language"),("word","word"),("lexeme","lexeme"),("sense","sense"),("gloss","archive_gloss"),("documented_model","stable_model"),("documented_first_component","first_component"))) or (x["old_model"],x["family"],x["language"])!=(g["old_model"],g["family"],g["language"]):
            raise ValueError("exact archived identity drift")
        if x["authority"] not in ALLOWED or x["frequency_F"] is not None or x["membership_changed"] or x["frequency_transferred"] or not x["development_only"] or x["source_status"]!="confirmed" or x["base_status"] not in ("derivative_working_only","owner_scope_retained") or not 0<=x["spelling_upper_F"]<=100:
            raise ValueError("membership or frequency promotion")
        if x["authority"]!=("prior_owner_working_scope" if x["base_status"]=="owner_scope_retained" else "exact_confirmed_archive_scope"):raise ValueError("authority mismatch")
        if not x["documented_model"].startswith("stage643:model:"+x["family"].split(":")[-1]+":"+x["language"]+":"):raise ValueError("model namespace")
        bymodel[x["documented_model"]].append(x);bypool[x["old_model"]].append(x)
    if base is not None:
        if digest(base)!=p["base_sha256"]:raise ValueError("frozen catalog changed")
        with sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True) as db:
            for i,x in binding.items():
                a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,split,status,payload from archival_diagnostic where id=?",(i,)).fetchone()
                if not a or a[:5]!=tuple(x[k] for k in ("family","language","word","lexeme","sense")) or a[5]=="base" or a[6:9]!=(x["old_model"],"development",x["base_status"]):raise ValueError("base identity/authority mismatch")
                d=json.loads(a[-1])
                if d["source_status"]!="confirmed" or d["gloss"]!=x["gloss"]:raise ValueError("archived reading changed")
                sp=json.loads(db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(x["language"],x["word"])).fetchone()[0])
                exact=cap_from_base(sp)
                if x["spelling_upper_F"]<exact-1e-10 or x["spelling_upper_F"]>exact+1e-8:raise ValueError("source cap not conservative replay")
    fq={r["scope"]:r["F"] for r in obj(w,FREQ)["records"]}
    oldreg={r["model"]:r for r in old["records"]}
    priorcaps={x["scope"]:x["F_spelling_upper"] for x in old0["additional_spelling_caps"]}
    affected=[]
    def rep(q,F):
        return dict(scope=q["scope"],lexeme=q["lexeme"],sense=q["sense"],word=q["word"],first_component=q["documented_first_component"],F=F)
    for k,d in sorted(bymodel.items()):
        g=groups.get(k,{});prev=oldreg.get(k,{})
        allrows=[reviewed[i] for i in g.get("archived_scopes_retained",[])]+d
        candidates=[q for q in allrows if q["authority"] in ALLOWED and not q.get("owner_derivative_rank_exclusion") and q.get("role")!="base"]
        ranks=[];values={}
        for q in candidates:
            F=fq.get(q["scope"],q["frequency_F"]);hi=priorcaps.get(q["scope"],q.get("spelling_upper_F",100))
            f=[F[0],min(F[1],hi)] if F else [0,hi]
            values[q["scope"]]=(q,f)
            ranks.append(dict(scope=q["scope"],lexeme=q["lexeme"],F=f,model=k,confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=F is not None,excluded=False))
        proof=select(k,ranks,True)
        r=None;c=None;status="unresolved_documented_frequency_or_membership"
        if proof["representative_scope"] is not None:
            q,f=values[proof["representative_scope"]];r=rep(q,f)
            status="selected_observed_frontier" if prev.get("status")=="selected_observed_frontier" and prev["working_representative"]["scope"]==q["scope"] else "selected_documented_subpool_pending_full_frontier"
        elif len(candidates)==1:
            q=candidates[0];c=rep(q,fq.get(q["scope"],q["frequency_F"]));status="sole_documented_derivative_frequency_not_confirmed"
        elif prev.get("working_representative"):status="hold_new_documented_competitor"
        affected.append(dict(model=k,family=d[0]["family"],language=d[0]["language"],archived_pool_ids=sorted(set(g.get("archived_pool_ids",[]))|{q["old_model"] for q in d}),archived_scopes_retained=sorted(q["scope"] for q in allrows),new_documented_scopes=sorted(q["scope"] for q in d),working_representative=r,conditional_representative=c,status=status,global_representative_certified=False))
    if affected!=p["affected_model_records"]:raise ValueError("model integration output mismatch")
    affectedmap={x["model"]:x for x in affected};models=sorted([x for k,x in oldreg.items() if k not in affectedmap]+affected,key=lambda x:x["model"])
    changed=[];totals=Counter();cf=cn=0;allgroups=[]
    for g in archives:
        d=bypool[g["old_model"]];rm=[i for i in g["scopes_awaiting_typed_frequency_proof"] if i in fq]
        prev=g["first_actual_blocker"];next_=prev
        forms=[i for i in g["scopes_awaiting_current_formative_proof"] if i not in binding]
        freq=sorted(set(i for i in g["scopes_awaiting_typed_frequency_proof"] if i not in fq)|{q["scope"] for q in d})
        if prev=="earliest_model_documentation_needed" and not forms:
            next_="original_lexeme_frequency_unresolved" if freq else "all_archival_admitted_scopes_documented_global_horizon_not_proven";cf+=1
        elif prev=="original_lexeme_frequency_unresolved" and not freq:
            next_="all_archival_admitted_scopes_documented_global_horizon_not_proven";cn+=1
        totals[next_]+=1
        if d or rm:
            x=dict(old_model=g["old_model"],family=g["family"],language=g["language"],counts={**g["counts"],"without_first_model":len(forms),"with_first_model_no_exact_F":len(freq)},scopes_awaiting_current_formative_proof=forms,scopes_awaiting_typed_frequency_proof=freq,model_keys=sorted(set(g["model_keys"])|{q["documented_model"] for q in d}),previous_first_blocker=prev,first_actual_blocker=next_,new_formations=sorted(q["scope"] for q in d),new_frequency_proofs=sorted(rm),not_a_normative_change=True,open_inventory=True)
            changed.append(x);allgroups.append({**g,**x,"outside_observation_counts_are_frozen_baseline":True})
        else:allgroups.append(g)
    if sorted(changed,key=lambda q:q["old_model"])!=p["changed_archive_groups"]:raise ValueError("archive transition mismatch")
    working=sum(bool(x.get("working_representative")) for x in models);conditional=sum(bool(x.get("conditional_representative")) for x in models)
    receipt=obj(w,"integrated-model-scope-evidence-receipt.json")
    stats=dict(existing_bound_models=len(oldreg),new_bound_models=len(models)-len(oldreg),total_bound_models=len(models),newly_integrated_documented_scopes=len(binding),previous_editorial_scope_count=len(old_forms),additional_documentary_scope_count=len(extras),documented_scope_count=receipt["scopes_with_documented_first_component"]+len(binding),working_representatives=working,conditional_representatives=conditional,unselected=len(models)-working,without_even_conditional_candidate=len(models)-working-conditional,full_archive_formation_blocker_transitions=cf,full_archive_frequency_blocker_transitions=cn,archival_groups=len(archives),archive_groups_affected=len(changed),first_blocker_counts=dict(totals),prior_frequency_certificates_applied_to_pending_scope_lists=sum(len(x["new_frequency_proofs"]) for x in changed),global_representatives_certified=0,production_changed=False)
    if stats!=p["metrics"]:raise ValueError("integration totals changed")
    if len(allgroups)!=4362 or sum(x["counts"]["total_retained"] for x in allgroups)!=8224 or len({x["model"] for x in models})!=len(models):raise ValueError("archive/model loss")
    return stats,models,allgroups

def verify(w,base=None):
    return build(w,base)[0]

def materialize(w,out,base=None):
    stats,models,groups=build(w,base);out.mkdir(parents=True,exist_ok=True)
    for name,rows in (("working-model-registry",models),("archived-group-blockers",groups)):
        data="".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in rows).encode()
        target=out/(name+".jsonl.gz");tmp=target.with_suffix(".partial");tmp.write_bytes(gzip.compress(data,mtime=0));tmp.replace(target)
        stats[name+"_sha256"]=sha256(data).hexdigest()
    target=out/"receipt.json";tmp=target.with_suffix(".partial");tmp.write_text(json.dumps(stats,sort_keys=True,indent=2)+"\n");tmp.replace(target)
    return stats
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path);parser.add_argument("--out",type=Path)
    a=parser.parse_args();w=Path(__file__).parent
    print(json.dumps(materialize(w,a.out,a.base) if a.out else verify(w,a.base),sort_keys=True))

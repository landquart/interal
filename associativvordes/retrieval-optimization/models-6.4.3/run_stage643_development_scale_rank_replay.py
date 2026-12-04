"""Replay development-only interval comparisons at four nested scales, not full acceptance."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import base64,gzip,json,struct
from run_stage643_development_scale_pilot import BASE,census,nested,unpack,need
from model_frequency_proof_gate import bounds,select

HEAD = "e3334c12efe00500a8d69bd18d5734325d42e046"
REGISTRY = "0518dc957f4833abd160e2c22e242cbf2a62fd3fd3cfe92e4b4380fa5638f119"
CAPS = "0739948f87084e1e8d402125f4eba303794ff8ef5b3f57f1d3bbf9f9148c1abb"
CAP_PACKET = "stage643-development-spelling-caps-20261204.json"

def digest(data):
    return sha256(data).hexdigest()

def load_caps(root):
    p=json.loads((root/CAP_PACKET).read_bytes())
    need(p["schema"]=="stage643-development-spelling-caps/1" and p["base_sha256"]==BASE
         and p["allocation"]=="spelling_upper_F_only" and p["raw_sha256"]==CAPS and p["slots"]==13241
         and not (p["production_changed"] or p["global_representative_certified"]),"spelling cap authority changed")
    raw=gzip.decompress(base64.b64decode("".join(p["gzip_base64_chunks"]),validate=True))
    need(digest(raw)==CAPS and len(raw)==8*p["slots"],"spelling cap bytes changed")
    data=struct.unpack("<"+"d"*p["slots"],raw)
    need(data[0]==-1 and all(v==-1 or 0<=v<=100 for v in data),"invalid spelling ceiling")
    have={f"et11:membership:{i}":v for i,v in enumerate(data) if v>=0}
    need(len(have)==p["count"]==7651,"spelling cap scope loss")
    return have

def registry(path,all_rows):
    known={i:(f,l) for i,f,l,_,_ in all_rows}
    by_id={}; keyed=set(); reps=[]
    for q in unpack(path,REGISTRY):
        k,f,l=q["model"],q["family"],q["language"]
        need(k not in keyed and not q["global_representative_certified"],"registry authority or identity drift")
        keyed.add(k)
        active=q.get("working_representative"); seen=set(q.get("new_documented_scopes",()))
        for candidate in (active,q.get("conditional_representative")):
            if candidate:seen.add(candidate["scope"])
        for i in seen & known.keys():
            need(known[i]==(f,l) and (i not in by_id or by_id[i]==k),"cross-lane or conflicting model binding")
            by_id[i]=k
        if active and active["scope"] in known:
            need(bounds(active["F"])[0]>0,"incumbent lacks verified positive lower bound")
            reps.append((k,f,l,active["scope"],active["lexeme"],tuple(active["F"])))
    return by_id,sorted(reps)

def comparison(frame,by_id,reps,caps):
    frame_ids={r[0] for r in frame}
    pools=defaultdict(list)
    for i,f,l,g,s in frame:pools[f,l].append(i)
    counts=Counter(); outcomes={}; by_language=defaultdict(Counter)
    for k,f,l,i,lexeme,F in reps:
        if i not in frame_ids:continue
        lo,hi=bounds(F); rows=[]; seen=[]
        for j in pools[f,l]:
            counts["candidate_rows_examined"]+=1
            proven=by_id.get(j)
            if j==i:
                need(proven==k,"incumbent model no longer explicitly bound")
                rows.append(dict(scope=j,lexeme=lexeme,F=list(F),model=k,excluded=False,
                                 confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=True))
                continue
            if proven is not None and proven!=k:
                counts["explicit_other_model_not_competing"]+=1
                continue
            upper=caps.get(j,100)
            counts["potential_rivals_with_frozen_caps" if j in caps else "potential_rivals_with_uncapped_default_100"]+=1
            rows.append(dict(scope=j,lexeme=j,F=[0,upper],model=proven or k,excluded=False,
                             confirmed_membership=False,first_component_proven=proven is not None,exact_lexeme_frequency=False))
            if upper>=lo:seen.append(j)
        # Closed means only the enumerated finite *sample*, never the current dictionary or normative inventory.
        finite=select(k,rows,True)
        actual=select(k,rows,False)
        need(actual["reason"]=="candidate_inventory_incomplete" and actual["representative_scope"] is None
             and actual["representative_lexeme"] is None,"incomplete inventory yielded a representative")
        need(actual["open_competitors"]==finite["open_competitors"]==sorted(seen),"rival accounting drift")
        won=finite["representative_scope"]==i
        need(won==(not seen),"interval gate changed strict/inclusive boundary")
        outcome="positive_floor_beats_all_in_sample_rivals" if won else "at_least_one_in_sample_rival_not_ruled_out"
        counts[outcome]+=1; by_language[l][outcome]+=1
        counts["withheld_by_incomplete_inventory_gate"]+=1
        outcomes[k]=(outcome,len(seen))
    return dict(sample_scope_count=len(frame_ids),incumbents_examined=len(outcomes),
                incumbents_not_in_sample=len(reps)-len(outcomes),comparison_counts=dict(sorted(counts.items())),
                outcomes_by_language={k:dict(sorted(v.items())) for k,v in sorted(by_language.items())},
                outcome_digest=digest(json.dumps(outcomes,sort_keys=True,separators=(",",":")).encode())),outcomes

def run(base,overlay,evidence,out):
    all_rows=census(base)
    caps=load_caps(evidence)
    by_id,reps=registry(overlay/"working-model-registry.jsonl.gz",all_rows)
    scale={}; prior={}
    for pct,frame in nested(all_rows):
        result,details=comparison(frame,by_id,reps,caps)
        need(prior.keys()<=details.keys(),"an incumbent disappeared in a larger nested sample")
        need(all(details[k][1]>=v[1] for k,v in prior.items()),"a captured rival disappeared at wider scale")
        result["previous_level_local_winners_now_blocked"]=sum(v[1]==0<details[k][1] for k,v in prior.items())
        scale[str(pct)]=result; prior=details
    receipt=dict(schema="stage643-development-scale-rank-replay/1",source_head=HEAD,base_sha256=BASE,
                 registry_raw_sha256=REGISTRY,development_cap_raw_sha256=CAPS,scale=scale,
                 explicit_development_incumbents_available=len(reps),split="development",
                 ranking_engine="existing model_frequency_proof_gate.select (finite sample plus real incomplete gate)",
                 rule="same family and language, exclude only explicit other model; unresolved rivals use frozen spelling upper cap or 100",
                 source_frequencies_not_reassigned=True,full_dictionary_pipeline_executed=False,
                 normative_denominator=None,independent_scores_computed=False,protected_scores_accessed=False,
                 global_representatives_certified=0,production_changed=False)
    out.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("base","overlay","evidence","out"):p.add_argument("--"+n,required=True,type=Path)
    run(**vars(p.parse_args()))

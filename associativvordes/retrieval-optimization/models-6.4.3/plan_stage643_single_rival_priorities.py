"""Plan leverage only: report exact current blockers for single unruled-out rivals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
from run_stage643_development_scale_pilot import census,unpack
from run_stage643_development_scale_rank_replay import comparison,registry,load_caps

BLOCK="f8b0e35da7cfb608ec683104bf70a4d31b4a03aee76969f99cf25b6646a944c5"
HELD={f"et11:membership:{i}" for i in (6981,8325,176,8844,1844)}
PLAN={"scopes_awaiting_current_formative_proof":"formation",
      "scopes_awaiting_typed_frequency_proof":"typed_frequency"}

def run(base,overlay,evidence,out):
    frame=census(base)
    by_id,reps=registry(overlay/"working-model-registry.jsonl.gz",frame)
    caps=load_caps(evidence)
    stale=set()
    blocked={}
    for b in unpack(overlay/"archived-group-blockers.jsonl.gz",BLOCK):
        for k,status in PLAN.items():
            for i in b[k]:
                if i in blocked:stale.add(i)
                blocked[i]=(b["language"],b["family"],status)
    if stale:raise ValueError("unexpected overlapping work streams")
    available=defaultdict(list)
    for i,f,l,_,_ in frame:available[f,l].append(i)
    candidates=defaultdict(list)
    for m,f,l,i,_,(lo,_) in reps:
        rem=[j for j in available[f,l] if j!=i and by_id.get(j,m)==m and caps.get(j,100)>=lo]
        if len(rem)==1:
            candidates[rem[0]].append(dict(model=m,incumbent_scope=i,lower_F=lo,family=f,language=l))
    parent,_=comparison(frame,by_id,reps,caps)
    accounted=Counter(); queue=[]
    for i,lane in candidates.items():
        p=blocked.get(i); key="held" if i in HELD else p[-1] if p else "not_fresh_in_pending_lists"
        accounted[key]+=len(lane)
        if key in PLAN.values():
            if any((l["language"],l["family"])!=p[:2] for l in lane):raise ValueError("scope crossed a family boundary")
            queue.append(dict(scope=i,language=p[0],family=p[1],proof_needed=key,
                insensitive_spelling_upper_F=caps.get(i,100),potential_local_comparisons=len(lane),records=lane))
    n=sum(accounted.values())
    if not (0<n<=len(reps) and parent["incumbents_examined"]==len(reps)):raise ValueError("comparison census changed")
    queue.sort(key=lambda q:(-q["potential_local_comparisons"],q["language"],q["scope"]))
    out.write_text(json.dumps(dict(schema="stage643-single-rival-priority-plan/1",only_current_development=True,potential_comparisons=n,
        affected_by_work_lane=dict(accounted),priority_queue=queue,assignments=0,global_representatives_certified=0,
        protected_scores_accessed=False,production_changed=False),sort_keys=True,indent=2)+"\n")
    print(n,dict(accounted),len(queue),[(r["scope"],r["proof_needed"])for r in queue[:10]])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("base","overlay","evidence","out"):p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))

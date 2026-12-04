"""Re-run the same guarded development rank replay before and after the reviewed packets."""
from argparse import ArgumentParser
from pathlib import Path
import json
import run_stage643_development_scale_rank_replay as e

REVIEWED = "3cfc773d467bd40c2b5777a69bfb1b22af37730caba5e65130f5cce68902a3c5"
INITIAL = "0518dc957f4833abd160e2c22e242cbf2a62fd3fd3cfe92e4b4380fa5638f119"
WIN = "positive_floor_beats_all_in_sample_rivals"

def run(base,before,after,evidence,out):
    frame=e.census(base); caps=e.load_caps(evidence)
    data=[]
    for path,pin in ((before,INITIAL),(after,REVIEWED)):
        e.REGISTRY=pin
        data.append(e.registry(path/"working-model-registry.jsonl.gz",frame))
    levels={}
    for pct,subset in e.nested(frame):
        (b,bi),(n,ni)=[e.comparison(subset,by,reps,caps) for by,reps in data]
        levels[str(pct)]=dict(scopes=len(subset),incumbents_before=b["incumbents_examined"],incumbents_after=n["incumbents_examined"],
            local_winners_before=b["comparison_counts"].get(WIN,0),local_winners_after=n["comparison_counts"].get(WIN,0),
            common_newly_clear=sorted(k for k in bi.keys()&ni.keys() if bi[k][0]!=WIN and ni[k][0]==WIN),
            common_newly_blocked=sorted(k for k in bi.keys()&ni.keys() if bi[k][0]==WIN and ni[k][0]!=WIN))
    z=levels["100"]
    if tuple(z[k] for k in ("incumbents_before","incumbents_after","local_winners_before","local_winners_after"))!=(674,674,24,40):
        raise ValueError("fixed before-after development evidence changed")
    result=dict(schema="stage643-working-rank-replay-delta/1",previous_registry_sha256=INITIAL,updated_registry_sha256=REVIEWED,
                scale=levels,full_dictionary_pipeline_executed=False,global_representatives_certified=0,
                production_changed=False,protected_scores_accessed=False)
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(z["local_winners_before"],z["local_winners_after"],len(z["common_newly_clear"]),len(z["common_newly_blocked"]))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("base","before","after","evidence","out"):p.add_argument("--"+a,type=Path,required=True)
    run(**vars(p.parse_args()))

"""Compute how tight missing source upper bounds must be for each observed challenger."""
from argparse import ArgumentParser
from pathlib import Path
from itertools import combinations
from collections import defaultdict
import json,gzip,math
from hashlib import sha256
from inventory_model_frequency_scopes import digest,dump
from review_frequency_model_frontier import recalc

MODEL="stage643:model:strig:fr:prefix:together:con"
NAMES=("constricteur","constrictif","constrictor","vasoconstricteur")
def run(w,repo):
    n="cross-source-model-frontier-ranking"
    b=gzip.decompress((w/(n+".jsonl.gz")).read_bytes())
    rec=json.loads((w/(n+"-receipt.json")).read_text())
    if sha256(b).hexdigest()!=rec["output_sha256"]:raise ValueError("outer working ranking changed")
    row,=[r for r in map(json.loads,b.splitlines()) if r["model"]==MODEL]
    floor=row["verified_floor"]
    names={z["key"] for z in row["observed_outside_candidates"] if z["can_overtake_current_floor"]}
    if not set(NAMES)<=names or not floor>0 or row["global_candidate_inventory_closed"]:raise ValueError("different observed incumbent scope")
    source={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if r["language"]=="fr"}
    a={}
    for s,v in source.items():
        p=repo/"frequency lists"/s
        if digest(p)!=v["sha256"]:raise ValueError("approved spelling observations changed")
        a[s]={w0:float(x) for g in json.loads(p.read_text()).values() for w0,x in g.items() if w0 in NAMES}
    result=[]
    for w0 in NAMES:
        with_record={s:a[s][w0] for s in source if w0 in a[s]}
        missing=sorted(set(source)-with_record.keys())
        # This is only the required strength of evidence in an illustrative
        # exact-literal scenario; a tested x is not written into any source lane.
        def f(x):
            z=[dict(source=s,ipm=[0,with_record.get(s,x)]) for s in source]
            return recalc(z,source)[0][1]
        low=f(0)
        if not missing:needed=None
        elif low>=floor:needed=None
        else:
            lo,hi=0.,300.
            for _ in range(60):
                mid=(lo+hi)/2
                if f(mid)>=floor:hi=mid
                else:lo=mid
            needed=lo
        result.append(dict(word=w0,observed_model=MODEL,incumbent_verified_positive_floor=floor,
            original_present_exact_literal_upper_scenario=with_record,missing_actual_sources=missing,
            only_hypothetical_F_upper_if_all_missing_were_zero=low,
            required_hypothetical_uniform_cap_on_each_missing_IPM_source=needed,
            conditional_not_a_source_observation=True,never_treat_missing_as_zero=True,global_pool_not_certified=True,production_changed=False))
    n="stage643-constringere-missing-bound-evidence-budget"
    receipt=dict(scoped_outside_literal_hypotheses=len(result),incumbent_floor=floor,not_a_rank_or_membership_change=True,
        production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),result))
    (w/(n+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n");print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.repo)

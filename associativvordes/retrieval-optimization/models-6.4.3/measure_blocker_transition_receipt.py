"""Compare fixed archived groups on two publicly committed proof snapshots."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json,re
from audit_remaining_earliest_source_paths import locked

NAME="stage643-exclusive-outstanding-evidence"
H=S="earliest_model_documentation_needed"
F="original_lexeme_frequency_unresolved"
C="all_archival_admitted_scopes_documented_global_horizon_not_proven"
G={H:0,F:1,C:2}
def load(path):
    return locked(path,NAME+".jsonl.gz",NAME+"-receipt.json","output_sha256")
def run(a,b,ac,bc,t0,t1,result):
    if not all(re.fullmatch(r"[0-9a-f]{40}",i) for i in (ac,bc)) or ac==bc:
        raise ValueError("use two distinct exact committed versions")
    start,end=[datetime.fromisoformat(v.replace("Z","+00:00")) for v in (t0,t1)]
    elapsed=(end-start).total_seconds()
    if elapsed<=0:raise ValueError("only fixed successive comparison windows are meaningful")
    prev,new=load(a),load(b)
    if set(prev)!=set(new):raise ValueError("cannot interpret movement when population changed")
    n=Counter();reversed_by=Counter();av=Counter()
    for k,x in prev.items():
        y=new[k]
        if (x["family"],x["language"],x["counts"]["total_retained"])!=(y["family"],y["language"],y["counts"]["total_retained"]):
            raise ValueError("model group identity, language or archived size changed")
        if x["first_actual_blocker"]!=y["first_actual_blocker"]:
            low,high=(x["first_actual_blocker"],y["first_actual_blocker"])
            n[low,high]+=1
            if low in G and high in G:
                if G[high]>G[low]:av[low]+=1
                elif G[high]<G[low]:reversed_by[high]+=1
    p=dict(previous_exact_archive_commit=ac,current_exact_archive_commit=bc,comparison_started=t0,comparison_ended=t1,
      measured_window_seconds=elapsed,archival_groups_checked=len(prev),unchanged_group_ids_sizes_languages=True,
      gate_transitions=[[x,y,count] for (x,y),count in sorted(n.items())],first_blocker_advanced=dict(sorted(av.items())),
      first_blocker_reverted=dict(sorted(reversed_by.items())),
      first_formative_blocker_advanced_per_wallclock_hour_for_this_interval=round(av[H]*3600/elapsed,2),
      not_an_end_date_or_quality_validation=True,no_global_closure_inferred_from_moved_groups=True,production_changed=False)
    result.write_text(json.dumps(p,sort_keys=True,indent=2)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("prior","current","output"):p.add_argument("--"+s,type=Path,required=True)
    for s in ("prior-id","current-id","start","end"):p.add_argument("--"+s,required=True)
    a=p.parse_args();run(a.prior,a.current,a.prior_id,a.current_id,a.start,a.end,a.output)

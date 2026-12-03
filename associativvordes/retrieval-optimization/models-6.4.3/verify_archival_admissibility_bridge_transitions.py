"""Verify an exact old admissibility bridge only changes its named archival groups."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from inventory_stage643_exact_remaining_work import locked
from verify_combined_formation_scope_transitions import archive_state

def run(before,after,cohort,out):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]+",cohort):raise ValueError("invalid cohort")
    older,a=archive_state(before); newer,b=archive_state(after)
    if older.keys()!=newer.keys() or len(older)!=4362 or any(a[k]!=b[k] for k in ("archives","archived_model_pools","scopes_with_exact_lexical_frequency","final_representatives")):
        raise ValueError("archival coverage or protected frequencies changed")
    rows=locked(after,cohort+".jsonl.gz",cohort+"-receipt.json","output_sha256")
    n="integrated-model-scope-evidence"
    ledger={r["scope"]:r for r in locked(after,n+".jsonl.gz",n+"-receipt.json","scope_sha256")}
    changed={k for k in older if older[k]["first_actual_blocker"]!=newer[k]["first_actual_blocker"]}
    expected={q["old_model"] for q in rows}
    if not rows or len(changed)!=len(rows) or changed!=expected:
        raise ValueError("the archival group transition does not equal the named bridge set")
    for q in rows:
        k,i=q["old_model"],q["archive_id"]
        old,now=older[k],newer[k];v=ledger[i]
        if (old["first_actual_blocker"],old["counts"]["current_admitted"],now["first_actual_blocker"],now["scopes_awaiting_typed_frequency_proof"])!=(
                "no_current_admissibility_proof",0,"original_lexeme_frequency_unresolved",[i]):
            raise ValueError("unexpected admissibility transition")
        if (v["authority"],v["documented_model"],v["frequency_F"],v["final_representative"])!=("exact_confirmed_archive_scope",q["stable_model"],None,None):
            raise ValueError("identity or lexical evidence crossed the admissibility boundary")
    r=dict(before=a,after=b,archive_development_groups_relinked=len(changed),validation_partition_unchanged=True,
           normative_memberships_created=0,production_changed=False,global_representatives_added=0)
    out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("before","after","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--cohort",required=True)
    a=p.parse_args()
    run(a.before,a.after,a.cohort,a.out)

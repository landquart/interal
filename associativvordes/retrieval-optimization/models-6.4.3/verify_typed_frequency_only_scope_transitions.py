"""Verify typed frequency work only advances its expected archival groups."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from inventory_stage643_exact_remaining_work import locked
from verify_combined_formation_scope_transitions import archive_state

def run(before,after,cohort,out):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]+",cohort):raise ValueError("invalid cohort")
    older,a=archive_state(before); newer,b=archive_state(after)
    if older.keys()!=newer.keys() or len(older)!=4362 or any(a[k]!=b[k] for k in ("archives","archived_model_pools","scopes_with_documented_first_component","bound_research_model_groups","final_representatives")):
        raise ValueError("archival coverage, models or final winners changed")
    rows=locked(after,cohort+".jsonl.gz",cohort+"-receipt.json","output_sha256")
    n="integrated-model-scope-evidence"
    ledger={r["scope"]:r for r in locked(after,n+".jsonl.gz",n+"-receipt.json","scope_sha256")}
    changed={k for k in older if older[k]["first_actual_blocker"]!=newer[k]["first_actual_blocker"]}
    expected={q["scope"]:q for q in rows}
    owners={}
    for k,g in older.items():
        for i in g["scopes_awaiting_typed_frequency_proof"]:
            if i in expected:
                if i in owners:raise ValueError("ambiguous pending archival frequency scope")
                owners[i]=k
    if not rows or len(expected)!=len(rows) or owners.keys()!=expected.keys() or b["scopes_with_exact_lexical_frequency"]-a["scopes_with_exact_lexical_frequency"]!=len(rows):
        raise ValueError("lexical frequency progress does not equal requested exact scopes")
    whole=set()
    for k in set(owners.values()):
        prev,now=older[k],newer[k]
        seen=set(prev["scopes_awaiting_typed_frequency_proof"])
        if set(now["scopes_awaiting_typed_frequency_proof"])!=seen-expected.keys() or \
           prev["scopes_awaiting_current_formative_proof"]!=now["scopes_awaiting_current_formative_proof"]:
            raise ValueError("frequency changed an unrelated archival scope or a formation blocker")
        if prev["first_actual_blocker"]=="original_lexeme_frequency_unresolved" and seen<=expected.keys():
            if now["first_actual_blocker"]!="all_archival_admitted_scopes_documented_global_horizon_not_proven":
                raise ValueError("completed group must still retain its external competitor requirement")
            whole.add(k)
    if changed!=whole:raise ValueError("unapproved frequency group transition")
    for i,q in expected.items():
        v=ledger[i]
        if v["documented_model"]!=q["model"] or v["frequency_F"]!=q["F"] or v["frequency_is_sense_specific"] or v["final_representative"] is not None:
            raise ValueError("identity or lexical evidence crossed the frequency boundary")
    r=dict(before=a,after=b,new_exact_lexical_intervals=len(rows),groups_advanced_to_external_competitor_coverage=len(changed),
           specific_senses_assigned_frequency=0,production_changed=False,global_representatives_added=0)
    out.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("before","after","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--cohort",required=True)
    a=p.parse_args()
    run(a.before,a.after,a.cohort,a.out)

"""Independently verify and summarize five exact compound group transitions."""
import argparse
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked

def run(before,after):
    name="stage643-exclusive-outstanding-evidence"
    def groups(path):
        return {r["old_model"]:r for r in locked(path,name+".jsonl.gz",name+"-receipt.json","output_sha256")}
    older,new=groups(before),groups(after)
    if older.keys()!=new.keys() or len(new)!=4362:
        raise ValueError("archive group inventory changed")
    changed={k for k in older if new[k]["first_actual_blocker"]!=older[k]["first_actual_blocker"]}
    co="vocabulum-naming-and-vocabulary-recipient-nouns"
    rows=locked(after,co+".jsonl.gz",co+"-receipt.json","output_sha256")
    if changed!={a["previous_single_formative_blocker_group"] for a in rows} or len(changed)!=5:
        raise ValueError("group transitions do not equal five proven formative scopes")
    for k in changed:
        ids = sorted(a["archive_id"] for a in rows if a["previous_single_formative_blocker_group"]==k)
        old,current=older[k],new[k]
        if (old["first_actual_blocker"],sorted(old["scopes_awaiting_current_formative_proof"]),
            current["first_actual_blocker"],sorted(current["scopes_awaiting_typed_frequency_proof"]))!=(
             "earliest_model_documentation_needed",ids,"original_lexeme_frequency_unresolved",ids):
            raise ValueError("the scope set did not move intact to the frequency boundary")
    def snapshot(path):
        r=json.loads((path/"integrated-model-scope-evidence-receipt.json").read_text())
        return {k:r[k] for k in ("archives","archived_model_pools","scopes_with_documented_first_component","bound_research_model_groups","scopes_with_exact_lexical_frequency","final_representatives","scope_sha256")}
    old,now=snapshot(before),snapshot(after)
    if now["scopes_with_exact_lexical_frequency"]!=old["scopes_with_exact_lexical_frequency"] or now["final_representatives"]!=old["final_representatives"]:
        raise ValueError("former model proof must not change frequency or representatives")
    report=dict(before=old,after=now,from_first_formation_blocker_to_frequency_only=len(changed),newly_finalized_representatives=0,
        source_cohort=json.loads((after/(co+"-receipt.json")).read_text())["output_sha256"],production_changed=False)
    (after/"stage643-vocabulum-whole-group-transition.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("before","after"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.before,a.after)

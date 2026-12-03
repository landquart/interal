"""Predict only the direct blocker delta of an exact formation bundle; never publish from it."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import json
from inventory_stage643_exact_remaining_work import locked

def calc(groups, old, permitted, reviewed):
    parent={}
    for g in groups:
        if g["first_actual_blocker"]!="earliest_model_documentation_needed":continue
        for scope in g["scopes_awaiting_current_formative_proof"]:
            if scope in parent:raise ValueError("archive scope assigned to two earliest-blocker groups")
            parent[scope]=g
    targets=defaultdict(set);receipts=set()
    for evidence in reviewed:
        scope=evidence["archive_id"]
        old_scope=old.get(scope)
        if scope in receipts or scope not in parent or scope not in permitted or old_scope is None:
            raise ValueError(f"duplicate, protected or unknown formation scope: {scope}")
        if (old_scope["documented_model"] is not None or old_scope["frequency_F"] is not None
           or old_scope["role"]=="base" or old_scope["authority"] not in ("exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted")
           or evidence["production_changed"] or not evidence["no_membership_or_frequency_transferred"]
           or not evidence.get("reference") or not evidence.get("first_component")
           or (evidence["family"],evidence["language"],evidence["lexeme"],evidence["sense"],evidence["word"])!=
              tuple(old_scope[k] for k in ("family","language","lexeme","sense","word"))
           or not evidence["stable_model"].startswith("stage643:model:"+evidence["family"].split(":")[-1]+":"+evidence["language"]+":")):
            raise ValueError(f"formation-only boundary changed: {scope}")
        receipts.add(scope)
        g=parent[scope]
        targets[g["old_model"]].add(scope)
    full=set(); partial={}
    for gid,scopes in targets.items():
        g=parent[next(iter(scopes))]
        remaining=set(g["scopes_awaiting_current_formative_proof"])-scopes
        if remaining:
            partial[gid]=sorted(remaining)
        else:
            full.add(gid)
    return dict(new_exact_formations=len(receipts),from_first_formation_blocker_to_frequency_only=len(full),
        partial_groups_still_evidentially_open=len(partial),affected_group_count=len(targets),
        newly_finalized_representatives=0,production_changed=False,
        whole_transition_groups=sorted(full),partially_updated_groups=partial,
        preview_only_full_replay_required_before_publish=True)

def main(w,b,cohorts,out,actual):
    if not cohorts or len(set(cohorts))!=len(cohorts):raise ValueError("expected unique cohorts")
    groups=locked(b,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    permitted={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
               for r in q["archive_scope_rows"] if r["input_partition"]=="development"}
    reviewed=[r for name in cohorts for r in locked(w,name+".jsonl.gz",name+"-receipt.json","output_sha256")]
    wanted={r["archive_id"] for r in reviewed}
    if not wanted<=permitted:raise ValueError("protected or non-development scope requested")
    old={r["scope"]:r for r in locked(b,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if r["scope"] in wanted}
    result=calc(groups,old,permitted,reviewed)
    if actual:
        q=json.loads(actual.read_text())
        for k in ("new_exact_formations","from_first_formation_blocker_to_frequency_only",
                  "partial_groups_still_evidentially_open","newly_finalized_representatives","production_changed"):
            if q[k]!=result[k]:raise ValueError(f"preview/full mismatch: {k}")
        new_groups=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
        before_={g["old_model"]:g for g in groups}
        after_={g["old_model"]:g for g in new_groups}
        if before_.keys()!=after_.keys():raise ValueError("full assembly changed archival group identity")
        changed={i for i in before_ if before_[i]["first_actual_blocker"]!=after_[i]["first_actual_blocker"]}
        if changed!=set(result["whole_transition_groups"]):raise ValueError("affected full group identities disagree")
        for i,scopes in result["partially_updated_groups"].items():
            if sorted(after_[i]["scopes_awaiting_current_formative_proof"])!=scopes:
                raise ValueError("preview/full incremental group slots disagree")
        result["compared_exact_full_transitions"]=True
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","before","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--actual",type=Path)
    p.add_argument("--cohort",action="append",required=True)
    a=p.parse_args()
    main(a.work,a.before,a.cohort,a.out,a.actual)

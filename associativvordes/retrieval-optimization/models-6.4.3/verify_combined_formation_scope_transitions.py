"""Verify multiple exact formation-only evidence cohorts in one archival replay."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
from inventory_stage643_exact_remaining_work import locked

def archive_state(work):
    x="stage643-exclusive-outstanding-evidence"
    groups={g["old_model"]:g for g in locked(work,x+".jsonl.gz",x+"-receipt.json","output_sha256")}
    xr="integrated-model-scope-evidence"
    digest=json.loads((work/(xr+"-receipt.json")).read_text())
    metrics={k:digest[k] for k in ("archives","archived_model_pools","scopes_with_documented_first_component","bound_research_model_groups","scopes_with_exact_lexical_frequency","final_representatives","scope_sha256")}
    return groups,metrics

def run(before,after,lanes,out):
    old,a=archive_state(before)
    new,b=archive_state(after)
    if old.keys()!=new.keys() or len(old)!=4362:
        raise ValueError("the fixed archival group identities changed")
    if any(a[k]!=b[k] for k in ("archives","archived_model_pools","scopes_with_exact_lexical_frequency","final_representatives")):
        raise ValueError("formation-only advances cannot change archival inventory, frequency count or final winners")
    if len(set(lanes))!=len(lanes) or not lanes:
        raise ValueError("a nonempty set of distinct cohorts is required")
    planned={};sources={}
    pending_group={i:k for k,g in old.items() for i in g["scopes_awaiting_current_formative_proof"]}
    for lane in lanes:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]+",lane):raise ValueError("invalid cohort name")
        rec=lane+"-receipt.json"
        r=json.loads((after/rec).read_text())
        rows=locked(after,lane+".jsonl.gz",rec,"output_sha256")
        sources[lane]=r["output_sha256"]
        if not rows: raise ValueError("empty evidence cohort")
        for q in rows:
            i=q["archive_id"]
            if lane in {"priority-located-formation-paths","direct-priority-same-reading-cohort","shared-injuria-and-clamor-exact-english-readings","italian-corpulenza-insignia-exact-readings","latin-memory-measure-and-civic-exact-readings","scots-assessment-and-spanish-laughable-readings","excess-excedo-numbered-boundary-noun","contract-and-eruption-numbered-readings","scriptum-shared-nominal-branches","english-exact-pay-present-inheritance","corporo-interruptus-solitas-exact-readings","facilis-magnificus-donum-romance-recipients","fr-it-exact-purpose-law-and-sign-readings","gratifico-english-whole-group-readings","sensus-english-whole-group-readings","mirabilis-exact-spelling-variant-readings","piedistallo-architectural-recipients","amortir-english-debt-readings","intercursus-communication-dealings-readings","reused-exact-pivot-recipient-cohort","parallel-sign-ag-assign-activar-readings","parallel-sal-curr-exact-readings","parallel-curr-fac-discursus-perfectus","parallel-pon-conjecture-readings","tendine-anatomical-formation","pon-spatial-oppose"}:
                m=pending_group[i]
                permitted=(q["no_membership_or_frequency_transferred"] and
                           r["new_memberships"]==r["frequencies_transferred"]==0)
            else:
                m=q["previous_single_formative_blocker_group"]
                permitted=q["membership_unchanged"] and not q["frequency_transferred"]
            if i in planned or not permitted or q["production_changed"]:
                raise ValueError(("overlapping or unauthorized formation-only proof",i))
            planned[i]=(m,q["stable_model"])
    n="integrated-model-scope-evidence"
    ledger={r["scope"]:r for r in locked(after,n+".jsonl.gz",n+"-receipt.json","scope_sha256")}
    planned_groups={}
    for i,(m,model) in sorted(planned.items()):
        r=ledger[i]
        if r["documented_model"]!=model or r["frequency_F"] is not None or r["final_representative"] is not None:
            raise ValueError(("mismatched assignment/unsourced inference in combined cohort",i))
        planned_groups.setdefault(m,[]).append(i)
    changed={k for k in old if old[k]["first_actual_blocker"]!=new[k]["first_actual_blocker"]}
    expected_whole=set()
    for k,scopes in planned_groups.items():
        prev,now=old[k],new[k]
        was=set(prev["scopes_awaiting_current_formative_proof"])
        if prev["first_actual_blocker"]!="earliest_model_documentation_needed" or not set(scopes)<=was:
            raise ValueError("unexpected prior surface for a formation")
        if set(now["scopes_awaiting_current_formative_proof"])!=was-set(scopes):
            raise ValueError("the target group changed any unplanned first-formation slot")
        if was==set(scopes):
            if now["first_actual_blocker"]!="original_lexeme_frequency_unresolved" or not set(scopes)<=set(now["scopes_awaiting_typed_frequency_proof"]):
                raise ValueError("completed formative work did not retain the unknown frequency requirement")
            expected_whole.add(k)
    if changed!=expected_whole or b["scopes_with_documented_first_component"]-a["scopes_with_documented_first_component"]!=len(planned):
        raise ValueError("the measured change did not match exactly the combined evidence")
    result=dict(before=a,after=b,unique_source_cohorts=sources,new_exact_formations=len(planned),
        from_first_formation_blocker_to_frequency_only=len(expected_whole),partial_groups_still_evidentially_open=len(planned_groups)-len(expected_whole),
        newly_finalized_representatives=0,production_changed=False)
    out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("before","after","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--cohort",action="append",required=True)
    a=p.parse_args()
    run(a.before,a.after,a.cohort,a.out)

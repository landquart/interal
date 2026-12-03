"""Count held validation groups separately from development admissibility work."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked

def run(w):
    blocker="stage643-exclusive-outstanding-evidence"
    groups=locked(w,blocker+".jsonl.gz",blocker+"-receipt.json","output_sha256")
    archive={g["model_id"]:g for g in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")}
    by_group=Counter();by_scope=Counter()
    for r in groups:
        if r["first_actual_blocker"]!="no_current_admissibility_proof":continue
        slots=archive[r["old_model"]]["archive_scope_rows"]
        if not slots or len(slots)!=r["counts"]["total_retained"]:raise ValueError("archive group no longer matches preserved slot count")
        p={q["input_partition"] for q in slots}
        if p<={"development","calibration"}: mark="development_evidence_to_reopen"
        elif p=={"internal_validation"}: mark="held_internal_validation_not_development_work"
        else: mark="mixed_or_other_partition_keep_separate"
        by_group[mark]+=1
        by_scope[mark]+=len(slots)
    r=dict(groups_by_partition_policy=dict(by_group),scopes_by_partition_policy=dict(by_scope),
           archived_admissibility_blocker_groups=sum(by_group.values()),
           aggregate_partition_counts_only=True,no_labels_or_comparisons_exported=True,
           no_closed_groups=0,production_changed=False,independent_acceptance_unchanged=True)
    (w/"stage643-partition-admissibility-audit.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    a=p.parse_args()
    run(a.work)

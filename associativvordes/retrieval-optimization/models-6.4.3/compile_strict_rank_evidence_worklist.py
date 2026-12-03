"""Keep audit history, avoid requiring point F for candidates already eliminated by interval."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from audit_remaining_earliest_source_paths import locked
from verify_english_gcide_first_models import load

def interval_state(cap,floor):
    if cap is None or floor is None or floor<=0:return "unbounded_or_no_positive_incumbent"
    if cap<floor:return "strictly_below_a_verified_leader_floor"
    if cap==floor:return "touching_bound_does_not_break_tie"
    return "overlap_or_higher_alternative_ceiling"

def run(w):
    r="cross-source-model-frontier-ranking"
    rank=load(w,r,"output_sha256")
    f="expanded-outside-model-neighbor-spelling-bounds"
    bounds=load(w,f,"output_sha256")
    p=load(w,"model-frequency-frontier-priorities","output_sha256")
    scope=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    m=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    raw=load(w,"stage643-frequency-evidence-target-plan","output_sha256")
    target={}
    for q in raw:
        k=(q["model"],q["word"],q["POS"])
        if k in target:raise ValueError("duplicate source evidence planning scope")
        target[k]=q
    exact_bounds={(q["model"],q["word"],q["pos"]):q for q in bounds}
    covered=set();policy_drops=set();teaser=set();model_states={};diagnostic=Counter();queries=[]
    for q in rank:
        floor=q["verified_floor"];model=q["model"];language=q["language"]
        open_archives=[]
        # Ledger distinguishes unknown F from missing exact scope, retained
        # archived membership, and disproven derivative without transfer.
        for o in q["observed_outside_candidates"]:
            proof=o["exact_source_consolidated_F"]
            upper=proof[1] if proof else o["highest_observed_ceiling"]
            rows=o["observations"]
            sk=[z for z in rows if "no_normative_competition_in_this_exact_owner_excluded_lexical_role" not in z and "grammatical_only_as_this_exact_verbal_reading" not in z and "different_independent_prefix_model_in_this_exact_role" not in z and "different_attested_homographic_parent_in_this_exact_route" not in z]
            key=(model,o["key"])
            if not sk or o["documented_separate_model"] is not None:
                policy_drops.add(key);continue
            proof_class=interval_state(upper,floor)
            diagnostic[language,proof_class]+=1
            if proof_class=="strictly_below_a_verified_leader_floor":
                if o["can_overtake_current_floor"]:raise ValueError("the approved comparison did not reach the same strict bound")
                covered.add(key);continue
            if not o["can_overtake_current_floor"]:continue # no F leadership claim allowed
            for z in sk:
                d=(model,z["word"],z["POS"]);answer=target.get(d)
                b=exact_bounds.get(d)
                if b and b["cannot_win_this_model_by_bound"]:continue # different typed competing route may remain
                options=answer.get("proof_target_options",[]) if answer else []
                open_archives.append(d)
                for a in options:
                    source=tuple(a["required_new_caps_by_source"]);teaser.add((model,z["word"],z["POS"],source))
                    queries.append(dict(model=model,word=z["word"],language=language,scope_POS=z["POS"],observed_floor=floor,
                       current_comparison_upper=upper,source_batch_keys=list(source),target_category=a["category"],
                       source_cap_needed_after_verification=a["sufficient_common_upper_IPM"],
                       candidate_frequency_not_fixed_in_this_plan=True,allowed_membership_not_changed=True,
                       scope_unknown_global_inventory_still_open=True))
        model_states[model]=len(set(open_archives))
    a_strict={"ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor"}
    archive_prune=set();archive_unique=set()
    for r0 in p:
        for reason,ss in r0["frontier_candidates_by_reason"].items():
            if reason not in a_strict:continue
            for cid,wrd in ss:
                q=scope[cid]
                if q["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}:continue
                if q.get("owner_derivative_rank_exclusion") or q["role"]=="base":raise ValueError("policy classification leaked into F diagnostics")
                if not q["frequency_F"]:
                    archive_prune.add((r0["model"],cid));archive_unique.add(cid)
    # Source steps sorted by shared ingestion/read batches and by the
    # magnitude of the pending comparison, not by raw word count.
    groups=defaultdict(list)
    for q in queries:groups[tuple(q["source_batch_keys"])].append(q)
    sorted_groups=sorted(groups.items(),key=lambda kv:(-len({q["model"] for q in kv[1]}),-len(kv[1]),kv[0]))
    n="stage643-interval-first-competitive-worklist"
    p60=dict(archive_groups_in_fixed_inventory=len(m),documented_model_keys_compared=len(rank),
        outside_model_spelling_pairs_with_strictly_lower_proven_upper=len(covered),
        archival_model_scope_pairs_without_point_frequency_already_strictly_lower=len(archive_prune),
        distinct_archival_lexical_scopes_in_that_pair_count=len(archive_unique),
        noncompetitive_due_to_other_exact_authority_or_grammatical_role=len(policy_drops),
        prioritized_source_batch_count=len(sorted_groups),useful_source_requests_for_possible_shift=len(teaser),
        scoped_observed_models_with_potential_outside_challenger_observation=sum(v>0 for v in model_states.values()),
        by_language_observed_interval_status=[[l,s,n] for (l,s),n in sorted(diagnostic.items())],
        point_frequency_obligation_not_waived_if_source_available_and_needed_for_archival_documentation=True,
        no_unknown_frequency_falsely_zero_published=True,normative_memberships_not_changed=True,
        no_global_model_pool_attestation=True,production_changed=False)
    p60["private_priority_source_batches_sha256"]=dump(w/(n+".jsonl.gz"),[
       dict(source_ids=list(k),observed_model_comparisons=len({q["model"] for q in v}),scoped_requests=v) for k,v in sorted_groups
    ])
    (w/(n+"-receipt.json")).write_text(json.dumps(p60,sort_keys=True,indent=2)+"\n")
    print(p60)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)

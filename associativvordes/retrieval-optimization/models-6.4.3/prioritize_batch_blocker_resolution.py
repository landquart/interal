"""Rank source-linked evidence batches by whole archived blocker movement, not by word count."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump
from audit_remaining_earliest_source_paths import locked

def read(work,label,field):
    raw=gzip.decompress((work/(label+".jsonl.gz")).read_bytes())
    rec=json.loads((work/(label+"-receipt.json")).read_text())
    if sha256(raw).hexdigest()!=rec[field]:raise ValueError(("evidence source identity changed",label))
    return list(map(json.loads,raw.splitlines()))
def number(u):
    # Unknown bounds are not collapsed to zero; the diagnostic ranking
    # leaves them conservatively competitive.
    return 100 if u is None else float(u)
def run(w):
    ledger=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    freeze=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    group={}
    for old in freeze.values():
        for i in old["scopes_awaiting_current_formative_proof"]+old["scopes_awaiting_typed_frequency_proof"]:
            if i in group:raise ValueError("archived scope recounted across old model groups")
            group[i]=old
    # The results below report the gains conditional on success of each
    # evidence cluster. Nothing is admitted by being cheaply obtainable.
    batches=defaultdict(set);pending=defaultdict(list)
    for a in read(w,"stage643-ducange-exact-alternative-medieval-coverage","local_private_named_source_locators_sha256"):
        i=a["scoped_archive"]
        if i not in group:continue
        for loc in a["entrant_article_candidates"]:
            k=("medieval_latin_editorial_entry",loc["entry_id"])
            batches[k].add(i);pending[k].append(loc["absolute_publisher_link"])
    for a in read(w,"stage643-classical-publisher-presentation-recovery","private_current_scope_diagnostics_sha256"):
        i=a["archive_id"]
        if i not in group:continue
        if len(a["candidate_ancient_publisher_loci"])!=1:continue
        loc=a["candidate_ancient_publisher_loci"][0]
        k=("remaining_classical_publisher_lexical_role",loc[0]);batches[k].add(i)
        pending[k].append("unique_classical_located_entry_requires_exact_current_semantic_reading")
    for a in read(w,"stage643-one-slot-legacy-gloss-recovery-queue","local_private_candidate_queue_sha256"):
        i=a["scope"]
        if i not in group or a["review_state"]!="one_old_pivot_with_directed_ancestry_check_gloss_in_original_dictionary":continue
        ptr,=a["possible_known_family_pivots"]
        k=("match_primary_editorial_paraphrase_to_verified_history",a["family"]+":"+ptr)
        batches[k].add(i)
        pending[k].append("source_direct_historical_role_known_but_gloss_not_bound")
    counts=Counter();out=[]
    for (tier,key),where in batches.items():
        g={group[i]["old_model"]:group[i] for i in where}
        can_remove=[]
        for p in g.values():
            if p["first_actual_blocker"]=="earliest_model_documentation_needed" and set(p["scopes_awaiting_current_formative_proof"])<=where:
                can_remove.append(p)
        potential=sorted(
             {p["old_model"] for p in g.values()
              if number(p["max_available_pending_spelling_F_ceiling"])>=p["best_positive_documented_F_floor"]})
        n=sum(bool(q["scopes_awaiting_typed_frequency_proof"]) for q in can_remove)
        row=dict(source_batch_type=tier,source_key=key,scopes=sorted(where),family_language=sorted({(ledger[i]["family"],ledger[i]["language"]) for i in where}),
            contributes_to_current_archival_groups=len(g),whole_groups_whose_first_blocker_this_batch_could_remove=len(can_remove),
            high_rank_uncertainty_groups_with_observed_upper_bound_not_below_best_floor=len(potential),
            conditional_F_only_transitions_after_formative_reply=n,source_locator_not_article_text=sorted(set(pending[tier,key])),
            original_membership_and_frequency_not_changed=True,requires_source_role_and_sense_review=True,production_changed=False)
        counts[tier]+=1;out.append(row)
    out.sort(key=lambda a:(-a["whole_groups_whose_first_blocker_this_batch_could_remove"],
           -a["high_rank_uncertainty_groups_with_observed_upper_bound_not_below_best_floor"],
           -len(a["scopes"]),a["source_batch_type"],a["source_key"]))
    n="stage643-ranked-batches-by-blocker-movement"
    p=dict(current_frozen_groups_with_audited_blocker=len(freeze),source_batches_sorted_by_conditional_whole_archived_group_gain=len(out),
        scoped_queries_without_any_assumed_new_model_or_frequency=len({s for a in out for s in a["scopes"]}),
        conditional_movable_first_blocker_counts_not_unique_not_actual=sum(a["whole_groups_whose_first_blocker_this_batch_could_remove"] for a in out),
        top_tier_counts=dict(sorted(counts.items())),no_raw_editorial_payload_published=True,
        never_independent_validation_or_final_group_closure=True,production_changed=False,
        private_batch_plan_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)

"""Classify every frozen group by its first actual proof blocker, without changing rank decisions."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,gzip
from inventory_model_frequency_scopes import dump
from prioritize_model_ranking_blockers import ELIGIBLE

def locked(w,name,rec,field):
    b=gzip.decompress((w/name).read_bytes())
    p=json.loads((w/rec).read_text())
    if sha256(b).hexdigest()!=p[field]:raise ValueError(("source bytes changed",name))
    return list(map(json.loads,b.splitlines()))

def run(w):
    raw="integrated-model-scope-evidence-receipt.json"
    scopes=locked(w,"integrated-model-scope-evidence.jsonl.gz",raw,"scope_sha256")
    pools=locked(w,"integrated-archived-model-frontiers.jsonl.gz",raw,"pool_sha256")
    facts={x["scope"]:x for x in scopes}
    pri=locked(w,"model-frequency-frontier-priorities.jsonl.gz","model-frequency-frontier-priorities-receipt.json","output_sha256")
    ranks={x["model"]:x for x in pri}
    rawf=locked(w,"raw-frequency-profiles-replayed.jsonl.gz","raw-frequency-replay-receipt.json","replay_sha256")
    upper={(x["language"],x["word"]):x["F_spelling_bound"][1] for x in rawf}
    horizon=locked(w,"expanded-outside-model-neighbor-spelling-bounds.jsonl.gz","expanded-outside-model-neighbor-spelling-bounds-receipt.json","output_sha256")
    routes=defaultdict(set)
    for x in horizon:
        routes[x["model"]].add((x["word"],x["pos"]))
    total=Counter();by=Counter();rows=[]
    for g in pools:
        candidates=[facts[i] for i in g["all_archived_scopes_retained"]]
        owner_rank_denied=[x for x in candidates if x.get("owner_derivative_rank_exclusion")]
        admitted=[x for x in candidates if x["authority"] in ELIGIBLE and not x.get("owner_derivative_rank_exclusion")]
        uncertain=[x for x in admitted if not x["documented_model"]]
        frequency=[x for x in admitted if x["documented_model"] and not x["frequency_F"]]
        if not candidates:st="no_active_archive_member"
        elif owner_rank_denied and not admitted:st="only_retained_scope_excluded_as_derivative_by_owner"
        elif not admitted:st="no_current_admissibility_proof"
        elif uncertain:st="earliest_model_documentation_needed"
        elif frequency:st="original_lexeme_frequency_unresolved"
        else:st="all_archival_admitted_scopes_documented_global_horizon_not_proven"
        total[st]+=1;by[g["language"],st]+=1
        # Largest eligible upper ceiling provides an investigation order only;
        # no group is excluded by the display range or its provisional score.
        needs=uncertain or frequency
        max_risk=max((upper.get((x["language"],x["word"]),100) for x in needs),default=None)
        models={a["documented_model"] for a in admitted if a["documented_model"]}
        observed=max((ranks[m]["verified_positive_F_floor"] for m in models),default=0)
        rows.append(dict(old_model=g["old_model"],language=g["language"],family=g["family"],
             counts=dict(total_retained=len(candidates),current_admitted=len(admitted),owner_excluded_from_derivative_rank=len(owner_rank_denied),without_first_model=len(uncertain),
                         with_first_model_no_exact_F=len(frequency)),
             scopes_awaiting_current_formative_proof=[a["scope"] for a in uncertain],
             scopes_awaiting_typed_frequency_proof=[a["scope"] for a in frequency],first_actual_blocker=st,
             open_inventory=not g["model_pool_closed"],max_available_pending_spelling_F_ceiling=max_risk,
             best_positive_documented_F_floor=observed,
             observations_of_outside_word_pos_hypotheses=sum(len(routes[m]) for m in models),
             model_keys=sorted(models),not_a_normative_change=True))
    if sum(total.values())!=4362 or sum(z["counts"]["total_retained"] for z in rows)!=8224:
        raise ValueError("groups or archived scopes not exhaustively accounted")
    rows.sort(key=lambda r:(r["first_actual_blocker"],-(r["max_available_pending_spelling_F_ceiling"] or 0),r["family"],r["language"],r["old_model"]))
    rec=dict(archive_groups_with_blocker_record=len(rows),retained_active_archive_members=8224,
        mutually_exclusive_first_blocker_counts=dict(total),by_language_first_blocker=[[l,t,n] for (l,t),n in sorted(by.items())],
        ordering_has_no_scope_cap=True,missing_evidence_not_imputed_as_zero=True,
        counts_descriptive_not_independent_quality_or_final_closure=True,production_changed=False,
        output_sha256=dump(w/"stage643-exclusive-outstanding-evidence.jsonl.gz",rows))
    (w/"stage643-exclusive-outstanding-evidence-receipt.json").write_text(json.dumps(rec,sort_keys=True,indent=2)+"\n")
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

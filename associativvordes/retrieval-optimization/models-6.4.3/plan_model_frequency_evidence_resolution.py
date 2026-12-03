"""Rank the source evidence needed to resolve each observed open model challenger."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

def run(w,repo):
    p=repo/"frequency-stage-4.7/source-lock.json"
    cfg={a["id"]:a for a in json.loads(p.read_text())["sources"]}
    prior=load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256")
    verified=load(w,"model-frequency-frontier-priorities","output_sha256")
    bymodel={q["model"]:q for q in verified}
    cohorts=Counter();reports=[];findings=Counter()
    for a in prior:
        f=bymodel[a["model"]]["verified_positive_F_floor"]
        if not f or a["cannot_win_this_model_by_bound"]:
            continue
        b={x["source"]:x["upper_spelling_ipm"] for x in a["approved_source_spelling_lanes"]}
        open_by_cat=defaultdict(list)
        for q,s in b.items():
            if s is None:open_by_cat[cfg[q]["category"]].append(q)
        if not open_by_cat:
            findings["every_observed_source_already_bounded"]+=1;continue
        def probe(h,cats):
            return recalc([dict(source=s,ipm=[0,h if v is None and cfg[s]["category"] in cats else v])
                           for s,v in b.items()],cfg)[0][1]
        original=probe(None,set())
        if abs(original-a["bounded_F"][1])>1e-10:raise ValueError("counterfactual has incorrect initial bound")
        infimum=probe(0,set(open_by_cat))
        direct=[]
        # A strict envelope score below the leader F establishes only what
        # new evidence would prove; no missing observation is inserted.
        for cat,src in sorted(open_by_cat.items()):
            if probe(0,{cat})>=f:continue
            lo=0;hi=1
            while hi<1_000_000 and probe(hi,{cat})<f:lo=hi;hi*=2
            hi=min(hi,1_000_000)
            for j in range(45):
                md=(lo+hi)/2
                if probe(md,{cat})<f:lo=md
                else:hi=md
            lo=int(1_000_000*lo)/1_000_000
            if probe(lo,{cat})>=f:continue
            direct.append(dict(category=cat,required_new_caps_by_source=sorted(src),sufficient_common_upper_IPM=lo,
                               cutoff_proved_archived_lexeme_F=f,hypothetical_challenger_F_ceiling=probe(lo,{cat})))
            cohorts[a["language"],cat,tuple(sorted(src))]+=1
        state="working_observed_group_single_category_suffices" if direct else (
            "must_resolve_multiple_open_categories" if infimum<f else "not_resolved_even_with_hypothetically_lowest_missing_caps")
        findings[state]+=1
        reports.append(dict(word=a["word"],language=a["language"],POS=a["pos"],model=a["model"],
            current_archived_floor_F=f,current_documented_challenger_F_ceiling=original,
            frequency_evidence_question=state,proof_target_options=direct,collective_zero_limit_only_diagnostic=infimum,
            unknown_ipm_not_imputed=True,new_model_or_membership_assigned=False,production_changed=False))
    r=dict(observed_open_challenger_questions=sum(findings.values()),method="monotonic counterfactual only, no source observation changed",
        categories_of_unresolved_questions=dict(findings),
        single_category_proof_collection_groups=[[l,k,list(s),n] for (l,k,s),n in sorted(cohorts.items(),key=lambda z:(-z[1],z[0]))],
        observed_incomplete_horizon_only=True,production_changed=False,
        output_sha256=dump(w/"stage643-frequency-evidence-target-plan.jsonl.gz",reports))
    (w/"stage643-frequency-evidence-target-plan-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.repo)

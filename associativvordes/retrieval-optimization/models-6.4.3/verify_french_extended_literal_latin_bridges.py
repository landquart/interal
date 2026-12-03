"""Confirm explicitly reviewed French historical loans sharing an earliest root branch."""
from argparse import ArgumentParser
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import LS_URL
from verify_english_gcide_first_models import load

# Exact historical clauses have been reviewed. Where the publisher attests a
# French or Italian intermediary in another reading, the selected archived
# reading and its earliest Latin substantive element still need to agree.
ACCEPT=set("""4431 1584 6958 1037 12577 2489 4439 4443 11874 1594 3101
 4433 8608 12374 4972 8607 3696 12318 12711 10083 11777 3164 5212 4301
 3780 10915 11456 5262 4305 2740 9665 6731 3051 10844 11453 9666
 7957 4299 7718 3782 11778 10852 11791 10918 9981 11246 3050""".split())
HOLD={"10419":"TLFi explicitly describes inter + sectio; the classical record names the different route through interseco, so the first operation is not inferred from one relay."}
def run(w):
    all_a=load(w,"french-extended-literal-latin-bridge-review","output_sha256")
    poses={q["archive_id"]:q for q in all_a}
    if len(all_a)!=len(poses) or {x.rsplit(":",1)[-1] for x in poses}!=ACCEPT|set(HOLD):
        raise ValueError("reviewed French branch scope changed")
    out=[]
    for key,a in sorted(poses.items()):
        i=key.rsplit(":",1)[-1]
        if i in HOLD:continue
        d,e,pre=a["documentary_path_loci"][0]
        if len(a["documentary_path_loci"])!=1 or not a["scope_remains_candidate_without_manual_validation"]:
            raise ValueError("reviewed exact donor or ultimate branch was changed")
        out.append(dict({k:a[k] for k in ("archive_id","family","word","lexeme","sense","language","exact_native_POS")},
            exact_archive_POS=a["exact_native_POS"],first_component=a["target_first_component"],stable_model=a["working_first_model"],
            reference=[a["observed_source"][0],[a["observed_source"][1],LS_URL,a["documentary_path_loci"]]],
            decision_reason="The exact French historical article attests the donor for this reading; the previously corroborated first model is retained through the shown older chain.",
            source_reading_reviewed_separately=True,model_pool_closed=False,normative_membership_changed=False,production_changed=False))
    h=dict(exact_first_branches_documented=len(out),native_article_branch_not_silently_changed=HOLD,
        production_changed=False,output_sha256=dump(w/"french-extended-verified-latin-bridges.jsonl.gz",out))
    (w/"french-extended-verified-latin-bridges-receipt.json").write_text(json.dumps(h,sort_keys=True,indent=2)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

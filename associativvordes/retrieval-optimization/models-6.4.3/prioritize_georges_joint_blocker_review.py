"""Rank exact alternative headings by whole unresolved archival group opportunity."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump

def load(w,name):
    b=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
    m=json.loads((w/(name+"-receipt.json")).read_text())
    if sha256(b).hexdigest()!=m["output_sha256"]:raise ValueError("current source audit is not byte reconciled")
    return list(map(json.loads,b.splitlines()))

def run(w):
    native=load(w,"stage643-georges1913-exact-head-locators")
    base=load(w,"stage643-exclusive-outstanding-evidence")
    marked={r["scope"]:r for r in native}; tags=defaultdict(list)
    count=0
    for g in base:
        if g["first_actual_blocker"]!="earliest_model_documentation_needed":continue
        waiting=set(g["scopes_awaiting_current_formative_proof"])
        if not waiting or not waiting<=marked.keys():continue
        count+=1
        cohorts=tuple(sorted({marked[i]["named_donor"] for i in waiting}))
        tags[cohorts].append(dict(old_model=g["old_model"],language=g["language"],target_scopes=sorted(waiting)))
    possible=[dict(exact_source_cohorts=list(cohort),whole_group_ids_and_scopes=g,
                   number_of_groups=len(g),no_authority_or_membership_change=True)
              for cohort,g in tags.items()]
    possible.sort(key=lambda q:(-q["number_of_groups"],len(q["exact_source_cohorts"]),q["exact_source_cohorts"]))
    name="stage643-georges-whole-first-blocker-worklist"
    receipt=dict(possible_whole_first_gate_opportunities=count,source_cohort_packages=len(possible),
      priority_groups_by_language=dict(Counter(g["language"] for q in possible for g in q["whole_group_ids_and_scopes"])),
      source_locator_is_not_a_formation_approval=True,groups_actually_advanced_by_this_plan=0,
      production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),possible))
    (w/(name+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    a=p.parse_args();run(a.work)

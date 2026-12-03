"""Measure what one extra source could decide, without accepting any counterfactual IPM."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
import json
from inventory_model_frequency_scopes import digest,dump
import gzip
from hashlib import sha256
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

ITEMS=("sûr","assurer","sécurité")
def run(w,repo):
    raw=gzip.decompress((w/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(raw).hexdigest()!=r["reviewed_bindings_sha256"]:raise ValueError("prior incumbent receipt mismatch")
    slot,=[a for a in map(json.loads,raw.splitlines()) if a["scope"]=="et11:membership:3358"]
    incumbent=slot["frequency_F"]
    cert=load(w,"stage643-french-securus-outside-exact-book-wiki-positive-guards","output_sha256")
    if sorted(a["scope_word"] for a in cert)!=sorted(ITEMS[:2]) or any(a["incumbent_F_range"]!=incumbent for a in cert):
        raise ValueError("candidate evidence refers to a different incumbent")
    cfg={v["id"]:v for v in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if v["language"]=="fr"}
    values={}
    for n,g in cfg.items():
        f=repo/"frequency lists"/n
        if digest(f)!=g["sha256"]:raise ValueError("approved spelling bytes changed")
        values[n]={w0:p for x in json.loads(f.read_text()).values() for w0,p in x.items() if w0 in ITEMS}
        if set(values[n])!=set(ITEMS):raise ValueError("exact literal spelling sensitivity not available")
    active={s for s in cfg if "lexique" in s or "lexik." in s}
    other=sorted(set(cfg)-active)
    output=[]
    for w0 in ITEMS:
        # Counterfactual upper sensitivity only: all other categories remain
        # artificially low for the scenario, with no source observation asserted.
        def scenarios(s):
            t=[dict(source=n,ipm=[values[n][w0] if n in s else 0,values[n][w0]]) for n in cfg]
            f=recalc(t,cfg)[0]
            return dict(hypothetical_known_lower=f[0],all_literal_spelling_projection_only=f[1],
                        can_theoretically_beat_current_observed_incumbent_upper=f[0]>incumbent[1])
        rows=[]
        for k in range(3):
            for v in combinations(other,k):
                rows.append(dict(extra_assumed_complete_positive_sources=list(v),**scenarios(active|set(v))))
        output.append(dict(word=w0,scenarios=rows,source_weights_or_memberships_not_modified=True,
            no_source_frequency_claimed=True,all_literals_are_sensitivity_not_proven_lexical_bounds=True,production_changed=False))
    n="stage643-french-securus-multi-source-counterfactual"
    p=dict(incumbent_exact_current_F=incumbent,examined_lexical_heads=len(output),
      candidate_can_win_by_one_new_full_literal_source_alone=[v["word"] for v in output[:2] if any(a["can_theoretically_beat_current_observed_incumbent_upper"] for a in v["scenarios"] if len(a["extra_assumed_complete_positive_sources"])==1)],
      conditional_only=True,no_missing_value_imputed=True,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),output))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.repo)

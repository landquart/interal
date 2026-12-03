"""Reuse unchanged historical discovery for a typed-frequency-only evidence update."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import gzip,json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

FIELDS=("scope","family","language","word","authority","documented_first_component","documented_model")
def structural(rows):
    return sorted(tuple(a[k] for k in FIELDS) for a in rows if a["documented_model"])

def get(w,p):
    return json.loads((w/p).read_text())
def run(w,prior):
    previous=load(prior,"integrated-model-scope-evidence","scope_sha256")
    current=load(w,"integrated-model-scope-evidence","scope_sha256")
    a,b=structural(previous),structural(current)
    if a!=b:raise ValueError("etymological/lexical seed topology changed: full search is necessary")
    t=sha256(json.dumps(a,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    old=get(prior,"integrated-model-scope-evidence-receipt.json")
    new=get(w,"integrated-model-scope-evidence-receipt.json")
    trans=get(prior,"transitive-documented-model-neighbors-receipt.json")
    if trans["scope_seed_sha256"]!=old["reviewed_bindings_sha256"]:raise ValueError("wrong original discovery input")
    route_raw=gzip.decompress((w/"transitive-documented-model-neighbors.jsonl.gz").read_bytes())
    if sha256(route_raw).hexdigest()!=trans["output_sha256"]:raise ValueError("retained historical routes changed")
    s="expanded-documentary-model-search"
    x=load(prior,s,"output_sha256")
    y=load(w,s,"output_sha256")
    if x!=y:raise ValueError("historical candidate generation outputs changed")
    trans["scope_seed_sha256"]=new["reviewed_bindings_sha256"]
    trans["frequency_only_rebase_unchanged_seed_structure_sha256"]=t
    (w/"transitive-documented-model-neighbors-receipt.json").write_text(json.dumps(trans,sort_keys=True,indent=2)+"\n")
    scores={a["model"]:a["verified_positive_F_floor"] or 0 for a in load(w,"model-frequency-frontier-priorities","output_sha256")}
    name="expanded-outside-model-neighbor-spelling-bounds"
    rows=load(prior,name,"output_sha256"); r=get(prior,name+"-receipt.json")
    if {a["model"] for a in rows}-scores.keys():raise ValueError("unknown model in outside frozen spelling scope")
    transitions=0
    for a in rows:
        v=scores[a["model"]]
        n=a["bounded_F"][1]<v
        if n!=a["cannot_win_this_model_by_bound"]:transitions+=1
        a["model_floor"]=v
        a["cannot_win_this_model_by_bound"]=n
    r["output_sha256"]=dump(w/(name+".jsonl.gz"),rows)
    r["strict_noncompetitive_leads"]=sum(x["cannot_win_this_model_by_bound"] for x in rows)
    (w/(name+"-receipt.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    p=dict(exact_seed_projection_sha256=t,unchanged_documented_lexical_model_scopes=len(b),
        unchanged_explicit_dictionary_routes=len(y),outside_spelling_envelopes_retained=len(rows),outside_route_decisions_updated=transitions,
        source_spelling_intervals_not_altered=True,production_changed=False)
    (w/"stage643-frequency-only-rebased-model-frontier-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","prior"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.prior)

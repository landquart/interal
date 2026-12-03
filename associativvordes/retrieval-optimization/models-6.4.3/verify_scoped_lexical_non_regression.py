"""Compare pinned exact earlier work against the current whole archival ledger."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump

def load(w,name,key):
    data=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
    sig=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())[key]
    if sha256(data).hexdigest()!=sig:raise ValueError("exact snapshot proof differs from its recorded archival digest")
    return {r["scope"]:r for r in map(json.loads,data.splitlines())},sig

def compare(w,old,label):
    prior,prior_hash=load(old,"integrated-reviewed-bindings","reviewed_bindings_sha256")
    cur,cur_hash=load(w,"integrated-model-scope-evidence","scope_sha256")
    states=Counter();details=[]
    supported_key_change={
      "et11:membership:2515":("stage643:model:ced:it:prefix:together:con","stage643:model:ced:it:prefix:intensive:con","con-","con-"),
      "et11:membership:11765":("stage643:model:ten:en:prefix:away:abs","stage643:model:ten:en:prefix:away:ab","abs-","ab-"),
      "et11:membership:11790":("stage643:model:ten:fr:prefix:away:abs","stage643:model:ten:fr:prefix:away:ab","abs-","ab-"),
      "et11:membership:11828":("stage643:model:ten:it:prefix:away:abs","stage643:model:ten:it:prefix:distance:abs","abs-","abs-"),
    }
    for i,a in sorted(prior.items()):
        b=cur[i]
        if any(b[k]!=a[k] for k in ("authority","word","language","family","lexeme","sense","gloss","old_model")):
            raise ValueError(("same exact lexical identity or original archival assignment not preserved",i))
        states["preserved_exact_prior_scope"]+=1
        m,n=a["documented_model"],b["documented_model"]
        f,g=a["frequency_F"],b["frequency_F"]
        if m and m!=n:
            if supported_key_change.get(i)!=(m,n,a["documented_first_component"],b["documented_first_component"]):
                raise ValueError(("unexplained formerly documented model regression",i,m,n))
            if not any(q.get("superseded_experimental_prefix_function_key")==m for q in b["evidence_locators"]):
                raise ValueError(("metadata correction did not retain its earlier unsupported research key",i))
            states["explicit_same_scope_metadata_correction"]+=1
            details.append(dict(scope=i,prior_model=m,current_model=n,role="known_documented_metadata_correction",old_and_new_F=[f,g],production_changed=False))
        elif m:states["prior_first_model_preserved"]+=1
        if f:
            if not g or g[0]<f[0]-1e-10 or g[1]>f[1]+1e-10:
                raise ValueError(("frequency proof weakened without a scoped source reason",i,f,g))
            states["prior_F_preserved_or_tightened"]+=1
            if g!=f:
                states["F_tightened"]+=1
                details.append(dict(scope=i,role="same_lexeme_closed_bounds_tightened",old_and_new_F=[f,g],production_changed=False))
    rec=dict(baseline_commit=label,baseline_preserved_source_sha256=prior_hash,current_exact_archival_scope_sha256=cur_hash,
             independently_classified_accounting=dict(states),unsafe_regressions=0,production_changed=False,
             output_sha256=dump(w/(f"non-regression-from-{label[:7]}.jsonl.gz"),details))
    (w/(f"non-regression-from-{label[:7]}-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--baseline-commit",required=True)
    a=p.parse_args();compare(a.work,a.baseline,a.baseline_commit)

"""Independently recompute actual scope-specific F with the frozen Decimal oracle."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json,sys
from pathlib import Path
from inventory_model_frequency_scopes import dump

def run(work,repo):
    paths=repo/"evaluation-stage-3.3"
    sys.path.insert(0,str(paths))
    import reference
    sources=json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]
    profiles=gzip.decompress((work/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    lock=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(profiles).hexdigest()!=lock["reviewed_bindings_sha256"]:raise ValueError("changed exact input profiles")
    ready=[];t=Counter()
    for x in map(json.loads,profiles.splitlines()):
        l=x["language"]
        conf={r["id"]:r["category"] for r in sources if r["language"]==l}
        seen=[]
        for lane in x["lexical_frequency_lanes"]:
            rows=lane["source_intervals"]
            o={y["source"]:dict(state="ambiguous",lo=y["ipm"][0],hi=y["ipm"][1]) for y in rows}
            if len(o)!=len(rows):raise ValueError("duplicate source observation")
            v=[float(a) for a in reference.frequency(conf,o)["F"]]
            if any(abs(a-b)>1e-9 for a,b in zip(v,lane["F"])):raise ValueError((x["scope"],v,lane["F"]))
            seen.append(v);t[l]+=1
        if not seen:continue
        independently_joined=[max(v[0] for v in seen),min(v[1] for v in seen)]
        if any(abs(a-b)>1e-9 for a,b in zip(independently_joined,x["frequency_F"])):
            raise ValueError("incorrect frequency interval merge for exact reading")
        ready.append(dict(scope=x["scope"],word=x["word"],language=l,sources=len(conf),F=independently_joined,
                    authority=x["authority"],lexeme_id=x["lexeme"],sense_specific_frequency=False))
    r=dict(reference="independent frozen Decimal oracle stage 3.3",scopes=len(ready),
      actual_frequency_lane_counts=dict(t),mismatches=0,changed_configured_frequency_weights=False,
      verified_reviewed_bindings_sha256=lock["reviewed_bindings_sha256"],
      verified_scope_sha256=dump(work/"independent-actual-frequency-intervals.jsonl.gz",ready),production_changed=False)
    (work/"independent-actual-frequency-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--repo",type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)

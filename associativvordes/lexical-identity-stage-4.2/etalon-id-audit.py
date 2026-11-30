#!/usr/bin/env python3
"""Read only archived identity keys and immutable inventory; never score or train on labels."""
import argparse, hashlib, json
from pathlib import Path
def h(b): return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def audit(root,lockfile):
    lock=json.loads(lockfile.read_bytes());db=root/"rebuilt";checks=json.loads((db/"SHA256SUMS.json").read_bytes())
    if h((db/"SHA256SUMS.json").read_bytes())!=lock["files"]["rebuilt/SHA256SUMS.json"]:raise ValueError("checkpoint manifest mismatch")
    for p,d in checks.items():
        path=db/p
        if not path.resolve().is_relative_to(db.resolve()) or h(path.read_bytes())!=d:raise ValueError("checkpoint file mismatch "+p)
    tables={};ids={};refs={}
    for path in sorted(db.glob("*.jsonl")):
        name=path.stem
        if name=="spelling_index":continue
        row_ids=set();count=0;missing=0
        with path.open(encoding="utf-8") as f:
            for line in f:
                r=json.loads(line);count+=1;i=r.get("id")
                if not isinstance(i,str) or not i:missing+=1;continue
                if i in row_ids:raise ValueError("duplicate identity in "+name)
                row_ids.add(i)
                # Record only identity and link keys; no labels, definitions, frequency values or evidence text.
                if name in ("senses","memberships","models","correspondences"):
                    refs[(name,i)]={k:r[k] for k in ("lexeme_id","sense_id","family_id","element_id","membership_id","model_id","correspondence_id") if isinstance(r.get(k),str)}
        ids[name]=row_ids;tables[name]={"rows":count,"ids":len(row_ids),"missingId":missing,"idSHA256":h(canonical(sorted(row_ids)))}
    fields={"lexeme_id":"lexemes","sense_id":"senses","family_id":"families","element_id":"elements","membership_id":"memberships","model_id":"models","correspondence_id":"correspondences"}
    broken={}
    for (name,i),r in refs.items():
        for k,v in r.items():
            dest=fields[k]
            if dest in ids and v not in ids[dest]:broken[name+"."+k]=broken.get(name+"."+k,0)+1
    return {"schema":"stage42-etalon-id-inventory/1","checkpoint":lock["source_checkpoint"],"sourceCommit":lock["source_commit"],"manifestSHA256":h((db/"SHA256SUMS.json").read_bytes()),"tables":tables,"brokenReferenceCounts":broken,"productionChanged":False,"independentTestUsedForDevelopment":False,"scope":"archive identity and reference inventory only, not a new identity alignment, gold audit or migration of semantic decisions"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--checkpoint",type=Path,required=True);p.add_argument("--lock",type=Path,required=True);a=p.parse_args()
    print(json.dumps(audit(a.checkpoint,a.lock),ensure_ascii=False,indent=2,sort_keys=True))

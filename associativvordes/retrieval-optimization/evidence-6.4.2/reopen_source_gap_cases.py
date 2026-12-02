"""Reopen the final finite scope/lexical-type source cohort."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump
from reopen_six_edition_heads import collect

def run(work,editions):
    raw=gzip.decompress((work/"additional-evidence-triage.jsonl.gz").read_bytes())
    pin=json.loads((work/"additional-evidence-triage-receipt.json").read_text())["output_uncompressed_sha256"]
    if sha256(raw).hexdigest()!=pin:raise ValueError("bad cohort source")
    rows=[r for r in map(json.loads,raw.splitlines()) if r["study_disposition"] in
          {"source_needs_scope_and_anchor","onomastic_or_nonordinary_pos_pending"}]
    if len(rows)!=34:raise ValueError("incomplete finite scope cohort")
    census=json.loads((work/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    hashes={l:h for l,u,_,h in [line.split("\t") for line in (editions/"sources.tsv").read_text().splitlines()]}
    req=defaultdict(set)
    for r in rows:req[r["language"]].add(r["word"])
    opened=defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={l:pool.submit(collect,l,editions/f"{l}.gz",hashes[l],census[l]["source_lines"],words) for l,words in req.items()}
        for l,j in jobs.items():
            _,a=j.result()
            for article in a:opened[l,article["word"]].append(article)
    out=[]
    for r in rows:
        q,l,w=(r[k] for k in ("query","language","word"));p=opened[l,w]
        print(q,l,w,[(x["line"],x["pos"],[s["glosses"] for s in x["reading_slots"]],
             [(t["name"],{k:v for k,v in t["args"].items() if k.isdigit()}) for t in x["etymology_templates"]][:6]) for x in p],flush=True)
        out.append({**r,"reopened":p})
    rec={"scope_cases":len(out),"distinct_edition_articles":sum(map(len,opened.values())),
         "sha256":dump(work/"reopened-finite-source-gaps-34.jsonl.gz",out),"production_changed":False}
    (work/"reopened-finite-source-gaps-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions)

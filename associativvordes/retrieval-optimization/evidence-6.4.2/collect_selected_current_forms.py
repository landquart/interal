"""Reopen the finite archive-anchored multi-hop candidates for lexical review."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

def collect(path,requested):
    found={}
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if i not in requested:continue
            if sha256(b).hexdigest()!=requested[i]:raise ValueError("article hash mismatch")
            a=json.loads(b)
            found[i]={"pos":a["pos"],"word":a["word"],"etymology_templates":a.get("etymology_templates",[]),
                "source_categories":a.get("categories",[]),"reading_slots":[{"glosses":s.get("glosses",[]),
                "tags":s.get("tags",[]),"form_of":s.get("form_of",[]),"alt_of":s.get("alt_of",[])}
                for s in a.get("senses",())]}
            if len(found)==len(requested):break
    if len(found)!=len(requested):raise ValueError("source lines lost")
    return found

def run(work,editions):
    raw=gzip.decompress((work/"screened-multihop-current-bases-646.jsonl.gz").read_bytes())
    proof=json.loads((work/"screened-multihop-current-bases-receipt.json").read_text())
    if sha256(raw).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("strict screen changed")
    exact=[r for r in map(json.loads,raw.splitlines()) if r["formal_decision"].startswith("archive_anchored_exact_current_formation")]
    if len(exact)!=59:raise ValueError("bad cohort")
    keymap=defaultdict(dict)
    for r in exact:
        for a in r["articles"][-2:]:
            prev=keymap[a["target"][0]].setdefault(a["line"],a["sha256"])
            if prev!=a["sha256"]:raise ValueError("conflicting source pins")
    with ProcessPoolExecutor(max_workers=4) as pool:
        future={l:pool.submit(collect,editions/f"{l}.gz",d) for l,d in keymap.items()}
        found={l:f.result() for l,f in future.items()}
    for r in exact:
        print(r["query"],r["language"],r["word"],r["verified_archive_base"][0]["archive_id"],end=" | ")
        for a in r["articles"][-2:]:
            raw=found[a["target"][0]][a["line"]]
            a["raw_context"]=raw
            s,=a["article_lexical_slots"]
            print(raw["word"],raw["reading_slots"][s]["glosses"],
                raw["etymology_templates"][a["slot"]].get("args"),end=" | ")
        print()
    h=dump(work/"current-forms-exact-context-59.jsonl.gz",exact)
    (work/"current-forms-exact-context-receipt.json").write_text(json.dumps({"sha256":h,"rows":len(exact)},sort_keys=True)+"\n")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions)

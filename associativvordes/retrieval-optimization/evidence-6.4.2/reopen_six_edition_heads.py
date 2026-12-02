"""Reopen all six full edition exports for pending graph scopes and archive boundaries."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256,file_digest
import gzip
import json
from pathlib import Path
from intake_stage642 import dump

def collect(lang,path,expected,census,exact):
    with path.open("rb") as f:actual=file_digest(f,"sha256").hexdigest()
    if actual!=expected:raise ValueError(f"{lang}: different dictionary edition")
    candidates=[]; n=0
    with gzip.open(path,"rb") as z:
        for n,b in enumerate(z,1):
            a=json.loads(b)
            if a.get("lang_code")!=lang or a.get("word") not in exact:continue
            if not isinstance(a.get("pos"),str):continue
            src=a.get("etymology_templates") or []
            tx=a.get("etymology_text") or a.get("etymology_texts") or []
            glosses=[{"slot":i,"glosses":s.get("glosses",[]),"tags":s.get("tags",[]),
               "alt_of":s.get("alt_of",[]),"form_of":s.get("form_of",[])} for i,s in enumerate(a.get("senses",()))]
            candidates.append({"language":lang,"word":a["word"],"pos":a["pos"],"line":n,"pin":expected,
               "raw_sha256":sha256(b).hexdigest(),"reading_slots":glosses,"etymology_templates":src,
               "etymology_text":tx})
    if n!=census:raise ValueError("Incomplete source census")
    return n,candidates

def run(work,editions,manifest):
    received=(work/"graph-and-form-screen-source-bindings.jsonl.gz")
    r=json.loads((work/"graph-and-form-screen-source-receipt.json").read_text())
    actual=gzip.decompress(received.read_bytes())
    if sha256(actual).hexdigest()!=r["uncompressed_sha256"]:raise ValueError("Input witness output differs")
    rows=list(map(json.loads,actual.splitlines()))
    remain={(x["scope"]["language"],x["scope"]["word"]) for x in rows}
    metadata=json.loads(manifest.read_text())["languages"]
    bylang={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        fs={lang:pool.submit(collect,lang,editions/(lang+".gz"),item["source"]["sha256"],item["census"],{w for l,w in remain if l==lang})
            for lang,item in metadata.items()}
        for l in sorted(fs):
            n,c=fs[l].result()
            bylang[l]={"source_lines":n,"articles":len(c),"distinct_titles":len({a["word"] for a in c}),
                       "slot_count":sum(len(a["reading_slots"]) for a in c),"articles_with_etymology":sum(bool(a["etymology_templates"] or a["etymology_text"]) for a in c),
                       "output_uncompressed_sha256":dump(work/f"reopened-exact-articles-{l}.jsonl.gz",c)}
            print(l,bylang[l],flush=True)
    rep={"status":"exact_titles_reopened_no_family_transfer","target_languages_titles":len(remain),
         "by_language":bylang,"published_memberships_changed":0,"production_changed":False,"closed_test_used":False}
    (work/"six-edition-head-reopening-receipt.json").write_text(json.dumps(rep,sort_keys=True,indent=2)+"\n")
    return rep

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions","manifest"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions,a.manifest)

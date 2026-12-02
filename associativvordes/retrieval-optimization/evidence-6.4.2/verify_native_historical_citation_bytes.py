"""Reopen raw German/Russian historical citations when their original editions remain available."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import file_digest,sha256
import json
from pathlib import Path
from intake_stage642 import dump

LOCK={
 "de":("raw-wiktextract-data.jsonl(2).gz","3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"),
 "ru":("raw-wiktextract-data.jsonl(1)(3).gz","98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da"),
}
def open_source(file,pin,requested):
    with file.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:raise ValueError("native source changed")
    result={}
    with gzip.open(file,"rb") as f:
        for i,line in enumerate(f,1):
            if i not in requested:continue
            actual=sha256(line).hexdigest();a=json.loads(line)
            result[i]={"read_sha256":actual,"lang":a.get("lang_code"),"title":a.get("word"),"pos":a.get("pos"),
                "reading_count":len(a.get("senses",[]))}
            if len(result)==len(requested):break
    return result

def run(work,sources):
    raw=gzip.decompress((work/"supplementary-historical-scopes.jsonl.gz").read_bytes())
    receipt=json.loads((work/"supplementary-historical-scopes-receipt.json").read_text())
    if sha256(raw).hexdigest()!=receipt["sha256"]:raise ValueError("historical cohort changed")
    rows=list(map(json.loads,raw.splitlines()))
    refs=defaultdict(set)
    for r in rows:
        for c in r["citations"]:
            if c["edition"] in LOCK:refs[c["edition"]].add(c["line"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs={ed:pool.submit(open_source,sources/LOCK[ed][0],LOCK[ed][1],ids) for ed,ids in refs.items()}
        articles={ed:f.result() for ed,f in jobs.items()}
    counts=Counter();tot=0
    for r in rows:
        for c in r["citations"]:
            ed=c["edition"]
            if ed not in LOCK:state="different_archive_or_edition"
            else:
                a=articles[ed].get(c["line"])
                if a and a["read_sha256"]==c["raw_sha256"]:
                    state="native_raw_article_byte_exact";c["native_raw_same_article"]={**a,"source_archive_sha256":LOCK[ed][1]}
                else:state="raw_native_line_did_not_match_exact_historical_witness"
            c["replay_status"]=state;counts[ed,state]+=1
        if any(x["replay_status"]=="native_raw_article_byte_exact" for x in r["citations"]):tot+=1
    report={"historical_witnesses":len(rows),"at_least_one_native_raw_article_verified":tot,
        "source_pins":{ed:LOCK[ed][1] for ed in refs},"status_by_edition":[[ed,s,n] for (ed,s),n in sorted(counts.items())],
        "sha256":dump(work/"supplementary-historical-native-bytes.jsonl.gz",rows),"production_changed":False}
    (work/"supplementary-historical-native-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","sources"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.sources)

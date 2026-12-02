"""Recover exact dictionary reading slots for new native-edition proposals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256,file_digest
import json
from pathlib import Path
from intake_stage642 import dump

def recover(path,witness):
    expected={r.get("pin",r.get("source_sha256")) for rows in witness.values() for _,r in rows}
    with path.open("rb") as f:actual=file_digest(f,"sha256").hexdigest()
    if expected!={actual}:raise ValueError("Pinned archive mismatch")
    found={}
    limit=max(witness)
    with gzip.open(path,"rb") as stream:
        for i,b in enumerate(stream,1):
            if i in witness:
                digest=sha256(b).hexdigest(); a=json.loads(b)
                for k,r in witness[i]:
                    if digest!=r["raw_sha256"] or any(a.get(f)!=r[f] for f in ("word","pos")) or a.get("lang_code")!=r["language"]:
                        raise ValueError(f"{path.name}:{i} witness does not bind")
                found[i]={"pos":a["pos"],"language":a["lang_code"],"word":a["word"],"line":i,"archive_sha256":actual,
                          "raw_sha256":digest,"senses":[{"slot":j,"glosses":s.get("glosses",[]),"tags":s.get("tags",[]),
                                  "form_of":s.get("form_of",[]),"alt_of":s.get("alt_of",[])} for j,s in enumerate(a.get("senses",()))]}
            if i==limit:break
    if set(found)!=set(witness):raise ValueError("Incomplete article extraction")
    return found

def run(root,archives):
    proposals=root/"productive-native-proposals-1322.jsonl.gz"; data=gzip.decompress(proposals.read_bytes())
    proof=json.loads((root/"productive-native-proposals-receipt.json").read_text())
    if sha256(data).hexdigest()!=proof["uncompressed_sha256"]:raise ValueError("Candidate checksum mismatch")
    rows=[r for r in map(json.loads,data.splitlines()) if r["retrieval_lane"]=="additional_candidate_pair" and not r["known_scopes"]]
    if len(rows)!=220:raise ValueError("Projected novel unbound cohort changed")
    bylang=defaultdict(lambda:defaultdict(list))
    for i,r in enumerate(rows):
        for v in r["candidate_routes"]:bylang[r["language"]][v["line"]].append((i,v))
    counts=Counter()
    with ThreadPoolExecutor(3) as pool:
        running={l:pool.submit(recover,archives[l],v) for l,v in bylang.items()}
        for l,p in running.items():
            articles=p.result()
            counts[l]=len(articles)
            for i,rs in bylang[l].items():
                for j,_ in rs:
                    into=rows[j].setdefault("reading_options",{})
                    into[i]=articles[i]
    for r in rows:
        r["reading_options"]=list(r["reading_options"].values())
        r["scope_status"]="dictionary_slots_reopened_not_yet_adjudicated"
    report={"scope":"new productive native proposals without prebound development IDs",
      "candidate_pairs":len(rows),"articles_by_language":dict(counts),
      "recorded_sense_slots":sum(len(a["senses"]) for r in rows for a in r["reading_options"]),
      "distinct_articles":sum(counts.values()),"canonical_membership_changes":0,
      "output_uncompressed_sha256":dump(root/"native-open-readings-220.jsonl.gz",rows)}
    (root/"native-open-readings-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","de","es","ru"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,{x:getattr(a,x) for x in ("de","es","ru")})

"""Measure explicit definition-based GLeMM edges from prior confirmed scopes."""
import argparse
import bz2
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time
from zipfile import ZipFile

from anchored_derivatives import seeds,stem_key
from raw_replay.replay import write
from reconcile_archives import stage02_records
from retrieval import check_pin, digest, open_snapshot, LANGUAGES, GLEMM_PIN

PIN="5c9f18f1bbbf5b67d62be1cfa6c58b53118006a221128a6c9fd4b051be8b64ab"
POS={"N":"noun","V":"verb","A":"adj","ADV":"adv","R":"adv"}

def prompt():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("inputs","accepted","glemm","previous","out"):p.add_argument("--"+n,type=Path,required=True)
    return p.parse_args()

def scan(archive,pool,counts):
    for art in sorted(json.loads(archive.read("source-lock.json"))["artifacts"],key=lambda x:x["id"]):
        lang=LANGUAGES[art["language"]]
        with archive.open(art["path"]) as data:
            if hashlib.file_digest(data,"sha256").hexdigest()!=art["sha256"]:raise ValueError("GLeMM inner pin")
        with archive.open(art["path"]) as stream,bz2.BZ2File(stream) as f:
            headers=f.readline().rstrip(b"\r\n").split(b"\t")
            if headers[:5]!=[b"lemma1",b"cat1",b"lemma2",b"cat2",b"stem"]:raise ValueError("GLeMM schema")
            for line,raw in enumerate(f,2):
                counts["lines_all"]+=1
                columns=raw.rstrip(b"\r\n").decode().split("\t")
                if len(columns)!=len(headers):raise ValueError("Malformed row")
                if art["format"]!="glemm_defs":continue
                counts["definition_rows"]+=1
                left,p1,right,p2,stem=columns[:5]
                if not stem or left==right:continue
                for a,p,b,q in ((left,p1,right,p2),(right,p2,left,p1)):
                    if not stem_key(lang,b) or p not in POS or q not in POS:continue
                    rows=pool.get(stem_key(lang,a),[])
                    if len({s["query"] for s in rows})!=1:continue
                    same=[s for s in rows if s["source_pos"]==POS[p]]
                    if not same:continue
                    for branch in same:
                        counts["witnesses"]+=1
                        yield {"query":branch["query"],"language":lang,"word":b,"status":"candidate_only",
                           "variant":"ard_definition_same_pos_seed","seed":branch,"target_pos":POS[q],
                           "source":{"id":art["id"],"line":line,"sha256":hashlib.sha256(raw).hexdigest(),
                              "values":columns,"header":[x.decode() for x in headers]},
                           "direction_proven":False,"membership_changed":False}

def main():
    a=prompt();start=time.monotonic();a.out.mkdir(parents=True,exist_ok=True)
    check_pin(a.previous,PIN); check_pin(a.glemm,GLEMM_PIN)
    prev={r["id"]:r for r in map(json.loads,a.previous.open(encoding="utf-8"))}
    if len(prev)!=800:raise ValueError("Regression frame")
    approved,table_pin=stage02_records(a.accepted)
    with open_snapshot(a.inputs) as db:pool=seeds(db,approved,set(prev))
    counts=Counter(); matched=defaultdict(list); pairs=set()
    wanted={(r["query"],r["language"],r["word"]):r for r in prev.values()}
    path=a.out/"definition-candidates.jsonl"
    def results():
        with ZipFile(a.glemm) as z:
            for r in scan(z,pool,counts):
                k=(r["query"],r["language"],r["word"]);pairs.add(k)
                if k in wanted:matched[k].append(r)
                yield r
    write(path,results())
    if counts["lines_all"]!=2_802_615:raise ValueError("GLeMM census")
    hit=[]
    for k,w in sorted(matched.items()):
        r=wanted[k]; same=any(e["target_pos"]==r["pos"] for e in w)
        hit.append({"id":r["id"],"query":k[0],"language":k[1],"word":k[2],
                    "prior_hit":r["prior_spelling_hit"],"known_exclusion":r["owner_excluded"],
                    "same_terminal_pos":same,"membership_changed":False,"witnesses":w})
    raw_gap=[r for r in hit if not r["prior_hit"] and not r["known_exclusion"]]
    selected=[r for r in raw_gap if r["same_terminal_pos"]]
    write(a.out/"matching-original-gaps.jsonl",hit)
    report={"glemm_sha256":GLEMM_PIN,"approved_registry_table_sha256":table_pin,
            "seed_spellings":len(pool),"exact_original_gap_ids_excluded_from_seeds":True,
            "counts":dict(counts),"distinct_pairs":len(pairs),"original_gap_overlap":len(hit),
            "known_exclusions_hit":sum(r["known_exclusion"] for r in hit),
            "new_candidate_spellings":len(raw_gap),"new_same_terminal_pos_candidate_spellings":len(selected),
            "by_language":dict(Counter(r["language"] for r in selected)),
            "seconds":round(time.monotonic()-start,3),"membership_promotions":0,"independent_test_used":False,
            "production_changed":False,
            "pins":{f.name:digest(f) for f in (path,a.out/"matching-original-gaps.jsonl")}}
    (a.out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__":main()

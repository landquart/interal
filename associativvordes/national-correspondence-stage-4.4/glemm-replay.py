#!/usr/bin/env python3
"""Replay the exact locked GLeMM bytes without rebuilding the entire SQLite index.
All source rows are counted; only permitted development matches are projected.
No source assertion is promoted to a reviewed identity or historical path."""
import argparse, bz2, hashlib, json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"associativvordes/lexical-identity-stage-4.2"))
from glemm_offline import LOCK, LANG, REV, REQ, fields, keys, record, stable
sys.path.insert(0,str(ROOT/"associativvordes/importers"))
from morphology_import import checked_path, validate_lock, hash_file

def select(task):
    language,kind,sha,size,expected,raw,targets=task
    artifact=f"GLeMM:{language}:{kind}.tsv.bz2"
    path=checked_path(raw,f"GLeMM/{language}/{kind}.tsv.bz2")
    if path.stat().st_size!=size or hash_file(path)!=sha:
        raise ValueError("GLeMM pin mismatch "+artifact)
    matched=[];count=0
    with bz2.open(path,"rb") as f:
        header=fields(f.readline())
        required=REQ+(["definition2","lemmatized_definition2"] if kind=="defs" else [])
        if len(header)!=len(set(header)) or not set(required)<=set(header):
            raise ValueError("Invalid GLeMM header "+artifact)
        indexes=[header.index("lemma1"),header.index("lemma2")]
        for line,data in enumerate(f,2):
            values=fields(data)
            if len(values)!=len(header) or not data.strip():
                raise ValueError("Invalid physical row "+artifact+":"+str(line))
            count+=1
            if any(targets.intersection(keys(LANG[language],values[i])) for i in indexes):
                matched.append(record(LANG[language],artifact,sha,line,header,data))
    if count!=expected:raise ValueError("GLeMM count mismatch "+artifact)
    return dict(id=artifact,language=LANG[language],sha256=sha,bytes=size,records=count,selected=len(matched)),matched

def main(raw,output):
    raw=Path(raw).resolve();output=Path(output).resolve()
    if output.is_relative_to(ROOT) or output.exists():raise ValueError("Fresh external output required")
    dev=(ROOT/"associativvordes/experimental-stage-3.2/reviewed-cases.json").read_bytes()
    devgit=hashlib.sha1(b"blob "+str(len(dev)).encode()+b"\0"+dev).hexdigest()
    prior=json.loads((ROOT/"audit/associative-index-stage-4.3/source-replay-receipt.json").read_text())
    assert devgit==prior["developmentGitBlob"]
    targets={l:set() for l in LANG.values()}
    for row in json.loads(dev)["rows"]:
        assert row["role"]=="development_diagnostic"
        targets[row["language"]].update(keys(row["language"],row["lemma"]))
    tasks=[]
    for language,items in LOCK.items():
        pin=json.loads((ROOT/"data/morphology-evidence/sources/locks"/f"glemm-{language}.json").read_text())
        validate_lock(pin,raw)
        tasks.extend((language,kind,sha,size,expected,raw,targets[LANG[language]]) for kind,sha,size,expected in items)
    counts=[]
    partial=output.with_suffix(output.suffix+".partial")
    try:
        with partial.open("x",encoding="utf-8",newline="\n") as out,ProcessPoolExecutor(max_workers=4) as pool:
            for summary,rows in pool.map(select,tasks):
                counts.append(summary)
                out.writelines(stable(row)+"\n" for row in rows)
        assert sum(x["records"] for x in counts)==2802615
        partial.rename(output)
    finally:
        partial.unlink(missing_ok=True)
    receipt=dict(scope="all 12 locked GLeMM files; candidate projection by stage 4.2 lookup keys",developmentGitBlob=devgit,
                 inputs=counts,projectedSHA256=hash_file(output),sourceRevision=REV,sourceRows=sum(x["records"] for x in counts),
                 selectedRows=sum(x["selected"] for x in counts),previousSelected=prior["replay"]["bySource"]["GLeMM"]["records"],
                 productionChanged=False,independentTestUsed=False)
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main(*sys.argv[1:])

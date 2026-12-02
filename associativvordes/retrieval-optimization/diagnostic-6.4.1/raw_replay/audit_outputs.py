"""Audit replay reproducibility and exact-scope coverage without opening held-out labels."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from .overlay import load_overlay
from .replay import load, sha

EXPECTED={"de":1344153,"ru":2737018,"enwiktionary-de":371793,"enwiktionary-en":1499161,
          "enwiktionary-es":814137,"enwiktionary-fr":404127,"enwiktionary-it":624122,"enwiktionary-ru":443260}

def need(value,name):
    if not value:
        raise ValueError(name)

def audit(first,second):
    _,_,old=load()
    prev={x["id"]:x for x in old}
    a=json.loads((first/"receipt.json").read_text())
    b=json.loads((second/"receipt.json").read_text())
    for r in (a,b):
        need({x["edition"]:x["lines"] for x in r["sources"]}==EXPECTED,"eight full source censuses")
    need({x["edition"]:x["sha256"] for x in a["sources"]}==
         {x["edition"]:x["sha256"] for x in b["sources"]},"source pins")
    for f in ("development-800.jsonl","route-candidates.jsonl"):
        need(sha(first/f)==sha(second/f)==a["output_pins"][f]==b["output_pins"][f],"deterministic output "+f)
    overlay=load_overlay(first)
    with (first/"development-800.jsonl").open(encoding="utf-8") as file:
        rows=[json.loads(line) for line in file]
    need(len(rows)==800 and {x["id"] for x in rows}==set(prev),"one row per development gap")
    by_language={l:Counter() for l in ("de","en","es","fr","it","ru")}
    by_class=Counter()
    exclusions=[]
    for row in rows:
        prior=prev[row["id"]]
        for field in ("query","family","language","word","lexeme_id","sense_id","owner_excluded","archival_disposition"):
            need(row[field]==prior[field],f"{field} at {row['id']}")
        need(row["canonical_membership_changed"] is False,"no change to membership")
        matches=row["raw_candidate_routes"]
        k=(row["query"],row["language"],row["word"])
        need(sum(map(len,matches.values()))==len(overlay.get(k,[])),"candidate witness rollup")
        for w in [x for group in matches.values() for x in group]+row["raw_titles"]:
            need(bool(re.fullmatch(r"[a-f0-9]{64}", w["raw_sha256"])),"raw hash")
        if row["owner_excluded"] and matches:
            exclusions.append({"id":row["id"],"language":row["language"],"word":row["word"],"methods":sorted(matches)})
        if row["owner_excluded"]:
            need(not row["new_raw_spelling_hit"],"no known exclusions counted as hits")
        c=by_language[row["language"]]
        c["gaps_original"]+=1
        c["with_exact_title"]+=bool(row["raw_titles"])
        c["archive_exact_title"]+=any(x["exact_headword"] for x in row["archive_source_records"])
        c["with_candidate_route"]+=bool(matches)
        c["additional"]+=row["new_raw_spelling_hit"]
        c["additional_typed_ancestry"]+=row["new_raw_spelling_hit"] and "typed_ancestry" in matches
        if not (row["prior_spelling_hit"] or row["new_raw_spelling_hit"]):
            c["still_without_candidate_route"]+=1
            by_class[row["archival_disposition"]]+=1
    need(sum(c["additional"] for c in by_language.values())==a["raw_union_new_spelling_hits"],"coverage arithmetic")
    return {"schema":"interal/6.4.1/raw-source-audit/1","total_raw_lines":sum(EXPECTED.values()),
         "stable_outputs":a["output_pins"],"distinct_candidate_spellings":len(overlay),
         "by_language":{k:dict(v) for k,v in by_language.items()},"remaining_by_disposition":dict(by_class),
         "known_exclusions_found_as_candidates":exclusions,"canonical_memberships_added":0,
         "independent_membership_quality":"not_measured","production_changed":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("first",type=Path);p.add_argument("second",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    buf=json.dumps(audit(a.first,a.second),ensure_ascii=False,indent=2)+"\n"
    if a.out:
        a.out.write_text(buf,encoding="utf-8")
    print(buf,end="")

if __name__=="__main__":
    main()

"""Audit candidates and compare strict witnesses without treating candidates as members."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata

from retrieval import check_pin,digest
from raw_replay.replay import write

PREVIOUS="5c9f18f1bbbf5b67d62be1cfa6c58b53118006a221128a6c9fd4b051be8b64ab"
def rows(p):
    with p.open(encoding="utf-8") as f:yield from map(json.loads,f)

def agreement(s):
    return " ".join(re.findall(r"\w+",unicodedata.normalize("NFC",s).casefold()))

def audit(first,second,previous,out):
    check_pin(previous,PREVIOUS); frame={x["id"]:x for x in rows(previous)}
    maps={}
    for mode in ("wiktionary","glemm"):
        root=first/mode;binary=(second/mode);a=json.loads((root/"receipt.json").read_text())
        b=json.loads((binary/"receipt.json").read_text())
        if mode=="wiktionary":
            pins={f'{r["language"]}-routes.jsonl':r["output_sha256"] for r in a["sources"]}
            pins2={f'{r["language"]}-routes.jsonl':r["output_sha256"] for r in b["sources"]}
            if a["variants"]!=b["variants"]:raise ValueError("Non-deterministic spelling metrics")
        else:pins=a["pins"];pins2=b["pins"]
        if pins!=pins2:raise ValueError("Non-deterministic witness digests")
        for f,pin in pins.items():
            check_pin(root/f,pin);check_pin(binary/f,pin)
            if any(r["seed"]["archive_membership_id"] in frame for r in rows(root/f) if "seed" in r):
                raise ValueError("Frozen missing ID leaked into discovery seeds")
        if digest(root/"matching-original-gaps.jsonl")!=digest(binary/"matching-original-gaps.jsonl"):
            raise ValueError("Non-deterministic overlap ledger")
        maps[mode]={x["id"]:x for x in rows(root/"matching-original-gaps.jsonl")}
    review=[]
    for id_ in sorted(maps["wiktionary"].keys()|maps["glemm"].keys()):
        r=frame[id_]
        if r["prior_spelling_hit"] or r["owner_excluded"]:continue
        wiki=maps["wiktionary"].get(id_,{}).get("candidates",[])
        gly=maps["glemm"].get(id_,{}).get("witnesses",[])
        wit=[]
        for x in wiki:
            if x["source"]["pos"]==r["pos"]:
                wit.append({"kind":"explicit_base_same_pos","source":x["source"],"base":x["base"]})
        for x in gly:
            a=x["source"]["values"];same=x["target_pos"]==r["pos"]
            # The definition in GLeMM describes lemma2, not lemma1.
            forward=a[2]==r["word"]
            samegloss=forward and bool(r["gloss"]) and agreement(a[7])==agreement(r["gloss"])
            wit.append({"kind":"glemm_definition_pair","source":x["source"],"base":x["seed"]["source_record_id"],
                        "same_terminal_pos":same,"definition_describes_target":forward,
                        "same_normalized_definition":samegloss,
                        "requires_root_branch_review":r["query"] in ("et11:element:da","et11:element:homo")})
        tier="explicit_same_pos_candidate" if any(x["kind"]=="explicit_base_same_pos" for x in wit) else (
            "matching_definition_and_pos" if any(x.get("same_terminal_pos") and x.get("same_normalized_definition") for x in wit)
            else "pos_only_candidate" if any(x.get("same_terminal_pos") for x in wit)
            else "spelling_only_or_wrong_pos")
        review.append({"id":id_,"family":r["family"],"language":r["language"],"word":r["word"],
            "lexeme_id":r["lexeme_id"],"sense_id":r["sense_id"],"archival_status":r["archival_disposition"],
            "expected_pos":r["pos"],"requested_gloss":r["gloss"],"classification":tier,"witnesses":wit,
            "canonical_membership_changed":False,"production_changed":False})
    if not review:raise ValueError("No experiment records")
    out.mkdir(parents=True,exist_ok=True)
    file=out/"novel-spelling-review.jsonl"
    write(file,review)
    rec={"schema":"interal/6.4.1/anchored-derivative-review/1","scopes":len(review),
         "classes":dict(Counter(x["classification"] for x in review)),
         "new_pos_consistent_candidates":sum(x["classification"]!="spelling_only_or_wrong_pos" for x in review),
         "by_language":dict(Counter(x["language"] for x in review if x["classification"]!="spelling_only_or_wrong_pos")),
         "independent_membership_quality":"not_measured","exact_root_boundary_required":True,
         "scientific_membership_added":0,"production_changed":False,"review_sha256":digest(file)}
    (out/"receipt.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(rec,ensure_ascii=False,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("first","second","previous","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();audit(a.first,a.second,a.previous,a.out)

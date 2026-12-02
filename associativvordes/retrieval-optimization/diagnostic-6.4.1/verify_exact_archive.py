"""Replay all 800 exact scopes against the read-only, real 6.4.1 lookup."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

from exact_archive import POSITIVE, read_archive, scope
from lookup import FamilyLookup, owner_scope_decisions
from retrieval import check_pin, digest, open_snapshot

ROOT=Path(__file__).parent
PREVIOUS="5c9f18f1bbbf5b67d62be1cfa6c58b53118006a221128a6c9fd4b051be8b64ab"
CLOSURE="4cd4e1229eb0505b101418b72ac34342fbfb840ea15b5db00a12e960cb51b567"
EXPECTED={POSITIVE:POSITIVE,"existing_owner_route":"owner_eligible",
          "later_exclusion":"owner_excluded","frequency_only_hold":"frequency_only_hold",
          "stage11_provisional_evidence":"stage11_provisional_evidence"}

def dump(path,records):
    p=path.with_suffix(".partial")
    with p.open("w",encoding="utf-8") as o:
        for record in records:
            o.write(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
    p.replace(path)

def review_inputs(previous):
    check_pin(previous,PREVIOUS)
    data={r["id"]:r for r in map(json.loads,previous.open(encoding="utf-8"))}
    cl=ROOT/"closure641/closure641.zip"
    check_pin(cl,CLOSURE)
    with ZipFile(cl) as z:
        provisional={r["id"]:r for r in map(json.loads,z.read("consolidated/provisional45.jsonl").splitlines())}
    source={}
    for name in ("provisional-source-review.tsv","provisional-source-review-addendum.tsv","scope-review-followup.tsv"):
        with (ROOT/name).open(encoding="utf-8") as f:
            for r in csv.DictReader(f,delimiter="\t"):
                source.setdefault("et11:membership:"+r["membership_id"],[]).append({"table":name,**r})
    if len(data)!=800 or len(provisional)!=45 or not all(i in source for i in provisional):
        raise ValueError("Missing or divergent review inputs")
    return data,provisional,source

def run(inputs,previous,out):
    evidence, provisional, source=review_inputs(previous)
    meta=json.loads((ROOT/"receipt.json").read_text())
    cp=ROOT/"confirmed-routes.jsonl"
    np=ROOT/"native-candidates.jsonl.gz"
    check_pin(cp,meta["output_pins"][cp.name]);check_pin(np,meta["candidate_archive_sha256"])
    out.mkdir(parents=True,exist_ok=True)
    records=[]; review=[]; bypass=Counter(); statuses=Counter(); unresolved=Counter()
    with open_snapshot(inputs) as db, cp.open(encoding="utf-8") as f, gzip.open(np,"rt",encoding="utf-8") as n:
        archive=read_archive(ROOT/"archive-ledger",db)
        found=FamilyLookup(db,map(json.loads,f),map(json.loads,n),archived=archive,decisions=owner_scope_decisions(db))
        for row in archive:
            id_=row["id"]; q,fam,lang,word,l,s=scope(row); ev=evidence[id_]
            if scope(ev)!=scope(row):
                raise ValueError("Unmatched scope ledger row: "+id_)
            actual=found.lookup(q,fam,lang,word,l,s)["scope_resolution"]
            if actual["status"]!=EXPECTED[row["status"]]:
                raise ValueError(f"{id_}: {actual['status']}")
            wrong=found.lookup(q,fam,lang,word,l,"audit:wrong-reading")["scope_resolution"]
            if (wrong["status"]!="unresolved" or wrong["previously_confirmed_archive_route"] is not None
                or ("previously_confirmed_archive_route" in found.lookup(q,fam,lang,word))):
                raise ValueError("Authority misapplied to another reading: "+id_)
            restored=actual["previously_confirmed_archive_route"] is not None
            if restored != (actual["status"]==POSITIVE):
                raise ValueError("Non-confirmed source marked as archived positive: "+id_)
            statuses[actual["status"]]+=1
            if restored and not ev["prior_spelling_hit"]:
                bypass[lang]+=1
            records.append({**row,"exact_lookup_state":actual["status"],
                "confirmed_archive_route_available":restored,
                "previous_spelling_discovery_hit":ev["prior_spelling_hit"],
                "new_spelling_discovery_hit":False,"wrong_sense_transferred":False,
                "canonical_membership_changed":False})
            if id_ in provisional:
                p=provisional[id_]
                latest=source[id_][-1]
                category=(latest["source_status"] if latest["table"]=="scope-review-followup.tsv" else p["state"])
                unresolved[category]+=not ev["prior_spelling_hit"]
                review.append({**p,"current_evidence_class":category,"word_pos":ev["pos"],
                    "requested_gloss":ev["gloss"],"sources_and_claims":source[id_],
                    "exact_article_locators":[{"edition":a["edition"],"line":a["line"],"raw_sha256":a["raw_sha256"],
                        "part_of_speech":a["pos"]} for a in ev["raw_titles"]],
                    "historical_root_boundary_or_other_gate_required":p["state"]!="wordform_or_alias_not_independent_model",
                    "exact_lookup_state":actual["status"],"spelling_route_present":ev["prior_spelling_hit"],
                    "canonical_membership_changed":False})
    if len(review)!=45 or sum(bypass.values())!=486 or sum(unresolved.values())!=43:
        raise ValueError("Unexpected change to frozen evaluation frame")
    dump(out/"exact-archive-800.jsonl",records)
    dump(out/"provisional-45-evidence.jsonl",review)
    rec={"schema":"interal/6.4.1/exact-authority-replay/1","scope_counts":dict(statuses),
         "archival_positive_with_no_preexisting_spelling_route":sum(bypass.values()),
         "by_language":dict(bypass),"provisional_without_spelling_route":dict(unresolved),
         "spelling_discovery_coverage":{"hits":6565,"total":7108},
         "previous_decisions_preserved":True,"wrong_sense_checks":len(records),
         "canonical_memberships_added":0,"independent_test_used":False,"production_changed":False,
         "outputs":{p.name:digest(p) for p in sorted(out.glob("*.jsonl"))}}
    (out/"receipt.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(rec,ensure_ascii=False,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("inputs","previous","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(a.inputs,a.previous,a.out)

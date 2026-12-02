"""Read full development candidate layers; never change scope resolution."""
from collections import defaultdict
import json

from retrieval import check_pin

LANGUAGES=frozenset(("de","en","es","fr","it","ru"))

def checked_items(path, digest, validator):
    check_pin(path,digest)
    with path.open(encoding="utf-8") as file:
        for r in map(json.loads,file):
            if (r.get("status")!="candidate_only" or r.get("language") not in LANGUAGES
                or not r.get("word") or r["seed"]["query"]!=r["query"]
                or not r["seed"].get("archive_membership_id") or not validator(r)):
                raise ValueError(f"{path.name}: inconsistent candidate row")
            yield r

def open_anchored(root):
    d=root/"wiktionary"; m=root/"glemm"
    rd=json.loads((d/"receipt.json").read_text())
    rm=json.loads((m/"receipt.json").read_text())
    if (rd.get("production_changed") is not False or rm.get("production_changed") is not False or
        rd.get("memberships_added")!=0 or rm.get("membership_promotions")!=0 or
        rd.get("seeds_exclude_all_original_gaps") is not True or
        rm.get("exact_original_gap_ids_excluded_from_seeds") is not True or
        {e["language"] for e in rd["sources"]}!=LANGUAGES):
        raise ValueError("Invalid candidate experiment receipt")
    out=defaultdict(list)
    for e in rd["sources"]:
        lang=e["language"]
        for r in checked_items(d/(lang+"-routes.jsonl"),e["output_sha256"],
            lambda r:r["source"]["edition"]=="enwiktionary-"+lang and r["relation"] in
                   ("explicit_same_language_derivation","explicit_affix_base")):
            out[r["query"],r["language"],r["word"]].append(r)
    p=m/"definition-candidates.jsonl"
    for r in checked_items(p,rm["pins"][p.name],lambda r:r.get("membership_changed") is False
                           and r.get("direction_proven") is False):
        out[r["query"],r["language"],r["word"]].append(r)
    return dict(out)

def attach_anchored(result,overlay,q,l,w):
    if overlay is None:return result
    return {**result,"prior_scope_anchored_candidates":overlay.get((q,l,w),[])}

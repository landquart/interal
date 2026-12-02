"""Lossless first partition of original 6.4 search candidates by evidence path.

Candidate rows keep their original keys and source masks. These lanes direct
review; they never assign a membership status or equate spellings with senses.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys
import time

LANGUAGES={"es","fr","it","de","en","ru"}
CANDIDATE_LAYERS=("proposal","owner_proposal","chain.delta","glemm.delta")
LANES={
 "historical_explicit_witness":("historical_explicit_link","historical_paradigm_extended","explicit_source_root_token","glemm_historical_compound"),
 "dictionary_or_native_route":("native_graph","typed_link","dictionary_seed","derived"),
 "morphology_only":("paradigm_native","paradigm_link","paradigm_stem","glemm_endpoint_literal","glemm_exact","glemm_linked_stem","glemm_native","glemm_normalized","glemm_paradigm_form","glemm_shared","glemm_stem_literal"),
 "legacy_search_only":("legacy_v2","v5"),
 "formal_or_untyped_only":("native_ancestor","native_edit1","native_literal","dictionary_form","donor_form","ru_projection","untyped_link"),
 "development_fallback_only":("development_only_fallback",),
}

def plan(db):
    bits=json.loads(db.execute("SELECT value FROM meta WHERE key='channels'").fetchone()[0])
    names=[k for s in LANES.values() for k in s]
    if set(names)!=set(bits) or len(names)!=len(bits):
        raise ValueError("Missing or repeated source channel")
    masks={k:sum(bits[x] for x in v) for k,v in LANES.items()}
    parts=Counter();groups=Counter();keys=Counter()
    for table in CANDIDATE_LAYERS:
        if table=="proposal":
            sql=("SELECT query,language,COUNT(*),CASE "+" ".join(f"WHEN mask & {v} > 0 THEN '{k}'" for k,v in masks.items())
                  +" ELSE 'missing_lane' END lane FROM proposal GROUP BY query,language,lane ORDER BY query,language,lane")
        else:
            lane={"owner_proposal":"owner_lookup_scope_not_a_decision","chain.delta":"directed_chain_candidate","glemm.delta":"glemm_stem_candidate"}[table]
            sql=f"SELECT query,language,COUNT(*),'{lane}' FROM {table} GROUP BY query,language ORDER BY query,language"
        for q,l,n,lane in db.execute(sql):
            if l not in LANGUAGES or lane=="missing_lane":raise ValueError((q,l,lane))
            groups[table,q,l,lane]=n
            keys[table]+=n
            parts[l,lane]+=n
    if tuple(keys[k] for k in CANDIDATE_LAYERS)!=(5466255,18438,5698,8556):
        raise ValueError("Immutable base does not match stage 6.4.1")
    return {"schema":"interal/6.4.2/candidate-review-lanes/1","membership_decisions_created":0,
            "normative_membership_changed":False,"production_changed":False,"closed_test_used":False,
            "base_candidates":sum(keys.values()),"candidate_layers":dict(keys),
            "candidate_counts_by_language_and_lane":[[l,k,n] for (l,k),n in sorted(parts.items())],
            "groups":[[table,q,l,k,n] for (table,q,l,k),n in sorted(groups.items())],
            "lane_order":list(LANES),"source_channel_membership":LANES,
            "note":"First lane only; original masks and all source provenance remain in the pinned DB."}

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("inputs","diagnostic","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.diagnostic))
    from retrieval import open_snapshot
    t=time.monotonic()
    with open_snapshot(a.inputs) as d:r=plan(d)
    a.out.write_text(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print({k:v for k,v in r.items() if k not in ("groups","source_channel_membership","candidate_counts_by_language_and_lane")})
    print("seconds",round(time.monotonic()-t,3))

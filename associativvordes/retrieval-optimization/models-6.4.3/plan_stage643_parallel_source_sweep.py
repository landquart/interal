"""Plan each shared source lookup once, then route evidence to separate language lanes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json
from pathlib import Path
from prioritize_stage643_complete_source_bundles import current_bundle
from audit_stage643_short_latin_lookup import lines

LANE={"en":2,"de":2,"fr":3,"es":4,"it":4,"ru":5}
BLOCKER_PIN="92dc3855cdc1ceb52fbef01bd8fe484e5d18330c5760b6112729b21d54110371"
MED_SCOPE_PIN="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"

def run(work,blockers,out):
    raw=gzip.decompress(blockers.read_bytes())
    if sha256(raw).hexdigest()!=BLOCKER_PIN:raise ValueError("wrong pinned development replay")
    med=gzip.decompress((work/"stage643-med-short-route-locators.jsonl.gz").read_bytes())
    if sha256(med).hexdigest()!=MED_SCOPE_PIN:raise ValueError("wrong pinned MED output")
    med={q["scope"]:q for q in map(json.loads,med.splitlines())}
    groups=list(map(json.loads,raw.splitlines()))
    plan,meta=current_bundle(work,groups)
    active={g["old_model"]:set(g["scopes_awaiting_current_formative_proof"]) for g in groups if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    pool=defaultdict(list);seen=set();requests=0
    for g in plan:
        model=g["archived_group"];ids=active[model];ranked=g["ranked_source_lookups"];emitted=set()
        for row in ranked:
            lookup=tuple(row["lookup"]);requests+=1
            for scope in row["recipient_scopes"]:
                if scope not in ids or scope in seen:raise ValueError("source routing writes the same recipient twice")
                i=med.get(scope,{})
                if i and (lookup!=("enm",i["donor"]) or i["old_model"]!=model):i={}
                public=[q["url"] for q in i.get("entries",[])] if i and i["lookup_status"] in {"unique_clean_head_locator","unique_clean_variant_locator"} else []
                pool[lookup].append(dict(scope=scope,prompt=LANE[g["language"]],family=g["family"],language=g["language"],archive_model=model,
                                         source_url_candidates=public,recipient_identity_still_requires_native_review=True,
                                         sole_pending_scope=len(ids)==1))
                seen.add(scope);emitted.add(scope)
        if emitted!=ids:raise ValueError("unrouted scope cannot be treated as complete")
    rows=[dict(lookup=k,recipients=sorted(v,key=lambda x:(x["prompt"],x["scope"])),editorial_review_required=True,automatic_decisions=False) for k,v in pool.items()]
    rows.sort(key=lambda t:(-sum(r["sole_pending_scope"] for r in t["recipients"]),-len({r["prompt"] for r in t["recipients"]}),-len(t["recipients"]),t["lookup"]))
    b=lines(rows);out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-parallel-source-sweep.jsonl.gz").write_bytes(gzip.compress(b,mtime=0))
    counts=Counter(r["prompt"] for t in rows for r in t["recipients"])
    rc=dict(blocker_pin=BLOCKER_PIN,output_sha256=sha256(b).hexdigest(),routed_scopes=len(seen),lookups_unique=len(rows),
            lookups_without_deduplication=requests,lookups_saved=requests-len(rows),
            cross_prompt_lookups=sum(len({r["prompt"] for r in t["recipients"]})>1 for t in rows),
            per_prompt=dict(sorted(counts.items())),sole_pending_recipients=sum(r["sole_pending_scope"] for t in rows for r in t["recipients"]),
            prior_published_evidence_reused=True,upstream=meta,changes_to_membership=0,production_changed=False,protected_scores_accessed=False)
    (out/"stage643-parallel-source-sweep-receipt.json").write_text(json.dumps(rc,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","blockers","out"):p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))

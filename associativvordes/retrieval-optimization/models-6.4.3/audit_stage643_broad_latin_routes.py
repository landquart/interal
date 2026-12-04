"""Index Latin donor hints for all eligible unresolved exact development scopes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import gzip

from audit_stage643_short_latin_lookup import LS_PIN,latin,lines,sweep
from audit_stage643_med_extended_active_routes import DEFERRED_WORDS
from audit_stage643_med_short_routes import key,payload,SKIP,EXCLUSIONS

TRIAGE="stage643-earliest-formation-blocker-source-triage"
TRIAGE_PIN="481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
BLOCKER_PIN="dba2dd12c1ed5270b598348831141f0e6763fb44c6d123c920c1e0a5f9e04a2a"
CACHED={
 "stage643-short-latin-evidence":"output_sha256",
 "stage643-latin-extended-active-routes":"output_sha256",
}
CODES={"la","la-lat","la-med","la-new"}
EXTENDED_HOLDS={"3564","4067","477"} # No reopening flags; source targets themselves are not adjudications.
HOLD_WORDS={
  "en":{"claimant","composer","proposal","dentin","scriptorium","conscript","resection"},
  "de":{"reklamieren","sensation"},
  "fr":{"dentine","courant","vocaliste","décroissance","binoculaire"},
  "es":{"dental","rectitud","pureza","volumen","jurado"},
  "it":{"certezza","nutritivo"},
  "ru":{"курсор","юриспруденция","реформа","экспортёр"},
}

def cached_hits(work):
    edges=set(); keys={}
    for stem,field in CACHED.items():
        rc=json.loads((work/(stem+"-receipt.json")).read_text())
        if rc["source_sha256"]!=LS_PIN or rc["protected_scores_accessed"]:
            raise ValueError("unapproved Latin locator input")
        for r in map(json.loads,payload(work/(stem+".jsonl.gz"),rc[field],True).splitlines()):
            la,head=r["route"]
            if la not in CODES or r["lookup_status"]=="not_latin_source":
                continue
            recipients=r.get("scopes",[r.get("scope")])
            edges.update((i,la,head) for i in recipients)
            k=latin(head)
            if k in keys and keys[k]!=r["heads"]:
                raise ValueError("exact Latin cache conflicts")
            keys[k]=r["heads"]
    return edges,keys

def run(work,blockers,source,out):
    blocker_rows=map(json.loads,payload(blockers,BLOCKER_PIN,True).splitlines())
    active={g["old_model"]:set(g["scopes_awaiting_current_formative_proof"]) for g in blocker_rows
            if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    if not active or any(not ids for ids in active.values()):
        raise ValueError("incomplete active formation blocker index")
    rc=json.loads((work/(TRIAGE+"-receipt.json")).read_text())
    if not rc["scope_ids_reviewed_only_in_development"] or rc["protected_validation_labels_accessed"] or rc["output_sha256"]!=TRIAGE_PIN:
        raise ValueError("unapproved development triage")
    rows=map(json.loads,payload(work/(TRIAGE+".jsonl.gz"),TRIAGE_PIN,True).splitlines())
    holds={(la,key(w)) for a in (HOLD_WORDS,DEFERRED_WORDS) for la,words in a.items() for w in words}
    for path in EXCLUSIONS:
        with gzip.open(work/path,"rt") as f:
            holds.update((r["language"],key(r["word"])) for r in map(json.loads,f))
    old,cache=cached_hits(work); counts=Counter(); wanted=defaultdict(list)
    for g in rows:
        mid=g["archival_group"]; current=active.get(mid)
        if current is None or g["contains_uninspected_non_development_scope"] or not g["hypotheses_only"]:
            continue
        la=g["language"]
        for r in g["pending_development_readings"]:
            i=r["scope"]
            if i not in current or len(r["exact_literal_slots"])!=1:
                continue
            if (la,key(r["word"])) in holds or i.rsplit(":",1)[1] in (SKIP|EXTENDED_HOLDS):
                counts["deferred_or_previous_owner"]+=1
                continue
            for code,head in sorted({tuple(x) for x in r["explicit_donor_lookup_hints"]}):
                if code not in CODES:
                    continue
                if (i,code,head) in old:
                    counts["prior_edge_not_repeated"]+=1
                    continue
                k=latin(head)
                if not k:
                    raise ValueError("empty normalized Latin donor")
                location,=r["exact_literal_slots"]
                wanted[k].append(dict(scope=i,language=la,family=g["family"],word=r["word"],
                     archive_model=mid,pos=r["archival_POS"],route=[code,head],native_locus=location,
                     sole_pending_scope=len(current)==1,chronological_fit_requires_editorial_review=code!="la"))
    source_blob=payload(source,LS_PIN)
    unmet=set(wanted)-cache.keys()
    exact=sweep(source_blob,unmet)
    result=[]
    for k,recipients in wanted.items():
        matched=cache[k] if k in cache else exact[k]
        category="unique_exact_classical_heading" if len(matched)==1 else "multiple_classical_headings" if matched else "no_exact_classical_heading"
        counts[category]+=1
        result.append(dict(normalized_latin_head=k,result=category,heads=matched,
              recipients=sorted(recipients,key=lambda r:(r["language"],r["scope"],r["route"])),cache_reused=k in cache,
              automatic_memberships=False,automatic_formations=False))
    result.sort(key=lambda e:(e["result"]!="unique_exact_classical_heading",
                -sum(r["sole_pending_scope"] for r in e["recipients"]),-len(e["recipients"]),e["normalized_latin_head"]))
    data=lines(result); out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-broad-latin-routes.jsonl.gz").write_bytes(gzip.compress(data,mtime=0))
    c=Counter(r["language"] for e in result for r in e["recipients"])
    receipt=dict(source_sha256=LS_PIN,triage_sha256=TRIAGE_PIN,blocker_raw_sha256=BLOCKER_PIN,counts=dict(counts),
      distinct_donor_keys=len(result),new_dictionary_queries=len(unmet),cache_reused=len(result)-len(unmet),
      eligible_scopes=len({r["scope"] for e in result for r in e["recipients"]}),
      distinct_scopes_with_unique_heading=len({r["scope"] for e in result if e["result"]=="unique_exact_classical_heading" for r in e["recipients"]}),
      prior_editorial_scope_or_public_dictionary_hit_does_not_confirm_formation=True,
      routes_by_recipient_language=dict(sorted(c.items())),protected_scores_accessed=False,changes_to_membership=0,
      changes_to_models=0,changes_to_frequency=0,output_sha256=sha256(data).hexdigest())
    (out/"stage643-broad-latin-routes-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","blockers","source","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))

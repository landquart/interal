"""One exact Latin lookup per new unheld pending donor heading; no automatic models."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from audit_stage643_short_latin_lookup import LS_PIN, latin, lines, sweep
from audit_stage643_med_extended_active_routes import DEFERRED_WORDS
from audit_stage643_med_short_routes import DB_PIN,key,payload,SKIP,EXCLUSIONS

PREVIOUS_ROUTES_PIN="5232eead2cfc2ff493c64e0a6ee59bc9a3733a9c2f477481833c6c7c70976fee"
BLOCKERS_PIN="7eda2522cff72a6b4d1f7b11b15b2bedd84a8d8ce42200a22cb7670855ff1efc"
LATIN_CODES={"la","la-lat","la-med","la-new"}
NEW_DEFERS={"3564"}  # Fresh scan does not reopen the documented dental-route dispute.

def run(work,blockers,base,source,out):
    old_rc=json.loads((work/"stage643-short-latin-evidence-receipt.json").read_text())
    if old_rc["protected_scores_accessed"] or old_rc["source_sha256"]!=LS_PIN:
        raise ValueError("wrong prior public source evidence")
    old=list(map(json.loads,payload(work/"stage643-short-latin-evidence.jsonl.gz",old_rc["output_sha256"],True).splitlines()))
    previous={i for r in old if r["route"][0]=="la" for i in r["scopes"]}
    old_by_key={}
    for r in old:
        la,heading=r["route"]
        if la!="la":
            continue
        donor=latin(heading)
        if donor in old_by_key and old_by_key[donor]!=r["heads"]:
            raise ValueError("prior lookup conflict")
        old_by_key[donor]=r["heads"]
    known={i:g["old_model"] for g in map(json.loads,payload(blockers,BLOCKERS_PIN,True).splitlines())
           for i in g["scopes_awaiting_current_formative_proof"] if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    routes=list(map(json.loads,payload(work/"stage643-parallel-source-sweep-0429.jsonl.gz",PREVIOUS_ROUTES_PIN,True).splitlines()))
    payload(base,DB_PIN)
    excluded={(k,key(w)) for k,ws in DEFERRED_WORDS.items() for w in ws}
    for path in EXCLUSIONS:
        with gzip.open(work/path,"rt") as f:
            excluded.update((r["language"],key(r["word"])) for r in map(json.loads,f))
    eligible=[]; counts=Counter()
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for route in routes:
            code,heading=route["lookup"]
            if code not in LATIN_CODES or not route["editorial_review_required"] or route["automatic_decisions"]:
                continue
            for r in route["recipients"]:
                i=r["scope"]
                if i in previous:
                    counts["scope_not_repeated"]+=1
                    continue
                if known.get(i)!=r["archive_model"] or i.rsplit(":",1)[1] in (SKIP|NEW_DEFERS):
                    counts["not_pending_or_known_hold"]+=1
                    continue
                q=db.execute("select language,word,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
                if not q or q[0]!=r["language"] or q[2]!="derivative_working_only" or (q[0],key(q[1])) in excluded:
                    counts["excluded_or_non_development"]+=1
                    continue
                if json.loads(q[3]).get("source_status")!="confirmed":
                    counts["unconfirmed_archive_scope"]+=1
                    continue
                eligible.append(dict(scope=i,language=q[0],word=q[1],archive_model=r["archive_model"],family=r["family"],route=[code,heading]))
    needles={latin(q["route"][1]) for q in eligible}
    novel=needles-old_by_key.keys()
    raw=payload(source,LS_PIN)
    exact=sweep(raw,novel)
    for r in eligible:
        nl=latin(r["route"][1]); reused=nl in old_by_key
        hits=old_by_key[nl] if reused else exact[nl]
        label="no_exact_classical_header" if not hits else "unique_documentary_head" if len(hits)==1 else "multiple_documentary_heads"
        counts[label]+=1
        r.update(heads=hits,lookup_status=label,reused_published_locator=reused,possible_chronology_mismatch=r["route"][0]!="la",
            recipient_history_still_requires_independent_review=True,classification_inferred=False)
    result=lines(sorted(eligible,key=lambda a:a["scope"]))
    out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-latin-extended-active-routes.jsonl.gz").write_bytes(gzip.compress(result,mtime=0))
    receipt=dict(source_sha256=LS_PIN, prior_receipt_sha256=sha256((work/"stage643-short-latin-evidence-receipt.json").read_bytes()).hexdigest(),
        source_route_pin=PREVIOUS_ROUTES_PIN,development_blocker_pin=BLOCKERS_PIN,deduplicated_new_queries=len(novel),
        prior_lookups_reused=len(needles)-len(novel),newly_routed_scopes=len(eligible),counts=dict(counts),
        output_sha256=sha256(result).hexdigest(),protected_scores_accessed=False,changes_to_membership=0,changes_to_models=0,changes_to_frequency=0)
    (out/"stage643-latin-extended-active-routes-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","blockers","base","source","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))

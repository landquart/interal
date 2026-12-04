"""Locate only new Middle English routes currently eligible in a pinned development replay."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from audit_stage643_med_short_routes import DB_PIN, EXCLUSIONS, SKIP, SOURCE, XML_PIN, key, lines, matches, payload

OLD="dd3adf622ec4da64cf5fcfd282e971c13ddb1a982c11a48a38527363ba466d74"
DEFERRED=set("2727 6946 2460".split()) # Unsettled identity/formation held outside this pass.
DEFERRED_WORDS={
 "en": {"claimant","composer","proposal","dentin","scriptorium","resection","conscript","swan","tendon"},
 "es": {"reja","herropea","harropea","pureza","jurado","volumen","confluencia","dental","mercancear","mercaderista","mercadista","incrédulo","rectitud"},
 "fr": {"pédicure","numérique","décroissance","binoculaire","contraindre","contrainte"},
 "it": {"nutritivo","certezza"}, "ru": {"курсор"},
}

def run(work, routes, route_pin, blockers, blocker_pin, base, xml, out):
    rplan=list(map(json.loads,payload(routes,route_pin,True).splitlines()))
    pools={s:q["old_model"] for q in map(json.loads,payload(blockers,blocker_pin,True).splitlines())
           for s in q["scopes_awaiting_current_formative_proof"] if q["first_actual_blocker"]=="earliest_model_documentation_needed"}
    seen={r["scope"] for r in map(json.loads,payload(work/"stage643-med-short-route-locators.jsonl.gz",OLD,True).splitlines())}
    payload(base,DB_PIN)
    excluded={(k,key(w)) for k,ws in DEFERRED_WORDS.items() for w in ws}
    for path in EXCLUSIONS:
        with gzip.open(work/path,"rt") as f:
            excluded.update((r["language"],key(r["word"])) for r in map(json.loads,f))
    counts=Counter()
    pending=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for route in rplan:
            la,heading=route["lookup"]
            if la!="enm" or not route["editorial_review_required"] or route["automatic_decisions"]:
                continue
            for r in route["recipients"]:
                i=r["scope"]
                if i in seen:
                    counts["prior_lookup_reused_not_repeated"]+=1
                    continue
                if pools.get(i)!=r["archive_model"] or i.rsplit(":",1)[1] in (SKIP|DEFERRED):
                    counts["known_hold_or_no_longer_pending"]+=1
                    continue
                q=db.execute("select family,language,word,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
                if not q or q[1]!=r["language"] or q[3]!="derivative_working_only" or (q[1],key(q[2])) in excluded:
                    counts["excluded_or_not_eligible"]+=1
                    continue
                m=json.loads(q[4])
                if m.get("source_status")!="confirmed":
                    counts["not_confirmed_archive_scope"]+=1
                    continue
                pending.append(dict(scope=i, family=q[0],language=q[1],word=q[2],old_model=r["archive_model"],donor=heading,
                    classification_inferred=False))
                seen.add(i)
    targets={key(r["donor"]) for r in pending}
    hits,n,_=matches(payload(xml,XML_PIN),targets)
    for r in pending:
        entries=hits[key(r["donor"])]
        r["entries"]=[q for q in entries if not q["flags"]]
        r["flagged_match_count"]=len(entries)-len(r["entries"])
        status="no_exact_clean_locator" if not r["entries"] else "multiple_clean_locators" if len(r["entries"])>1 else f"unique_clean_{r['entries'][0]['exact_kind']}_locator"
        r["lookup_status"]=status
        counts[status]+=1
    data=lines(sorted(pending,key=lambda r:r["scope"]))
    out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-med-extended-active-routes.jsonl.gz").write_bytes(gzip.compress(data,mtime=0))
    receipt=dict(source_page=SOURCE, source_pin=XML_PIN, source_entry_count=n, prior_locator_pin=OLD,
        input_route_pin=route_pin, development_blocker_pin=blocker_pin, counts=dict(counts), unique_new_queries=len(targets),
        newly_routed_scopes=len(pending),output_sha256=sha256(data).hexdigest(),
        changes_to_membership=0,changes_to_models=0,changes_to_frequency=0,protected_scores_accessed=False)
    (out/"stage643-med-extended-active-routes-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","routes","blockers","base","xml","out"):
        p.add_argument("--"+n,type=Path,required=True)
    for n in ("route-pin","blocker-pin"):
        p.add_argument("--"+n,required=True)
    run(**vars(p.parse_args()))

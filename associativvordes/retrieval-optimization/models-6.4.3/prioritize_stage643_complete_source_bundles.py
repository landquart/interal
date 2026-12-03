"""Plan whole-group review bundles while preserving each independent missing proof."""
from argparse import ArgumentParser
from collections import defaultdict, Counter
from hashlib import sha256
from pathlib import Path
import gzip
import json
from inventory_model_frequency_scopes import dump
from plan_stage643_shared_formation_graph import TRIAGE, LABEL as GRAPH

OUT="stage643-complete-source-bundles"

def read(w,name,digest_field):
    rc=json.loads((w/(name+"-receipt.json")).read_text())
    raw=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
    if rc["protected_validation_labels_accessed"] or sha256(raw).hexdigest()!=rc[digest_field]:
        raise ValueError("unapproved or protected source-bundle input")
    return rc,list(map(json.loads,raw.splitlines()))

def bundle(graph, groups):
    key_scopes={ (row["historical_lookup"]["language"],row["historical_lookup"]["heading"]):
                 {r["scope"] for r in row["eligible_recipients"]} for row in graph }
    by_scope=defaultdict(set)
    for k,scopes in key_scopes.items():
        for scope in scopes:
            by_scope[scope].add(k)
    output=[]; deferred=0
    for g in groups:
        r={q["scope"] for q in g["pending_development_readings"]}
        if not r or g["contains_uninspected_non_development_scope"] or not r<=by_scope.keys():
            deferred+=1
            continue
        remain=set(r); chosen=[]
        while remain:
            options={k for i in remain for k in by_scope[i]}
            k=min(options,key=lambda k:(-len(key_scopes[k]&remain),-len(key_scopes[k]),k))
            batch=key_scopes[k]&remain
            chosen.append(dict(lookup=list(k),recipient_scopes=sorted(batch),dependent_scopes_elsewhere=len(key_scopes[k]-r)))
            remain-=batch
        output.append(dict(archived_group=g["archival_group"],family=g["family"],language=g["language"],
            ranked_source_lookups=chosen,all_pending_development_scopes_routed=len(r),
            retrieval_hypotheses_not_formations=True,requires_independent_review_for_each_scope=True))
    output.sort(key=lambda t:(len(t["ranked_source_lookups"]),-t["all_pending_development_scopes_routed"],
        -sum(q["dependent_scopes_elsewhere"] for q in t["ranked_source_lookups"]),t["archived_group"]))
    return output,deferred

def run(w):
    tr, groups=read(w,TRIAGE,"output_sha256")
    gr, graph=read(w,GRAPH,"private_graph_sha256")
    if gr["source_triage_sha256"]!=tr["output_sha256"]:
        raise ValueError("graph and current triage differ")
    out,d=bundle(graph,groups)
    selected={tuple(q["lookup"]) for g in out for q in g["ranked_source_lookups"]}
    r=dict(group_census=len(groups),groups_with_source_route_for_every_pending_scope=len(out),
        groups_retained_without_complete_routing=d,planned_group_counts_by_lookups=dict(sorted(Counter(
              len(g["ranked_source_lookups"]) for g in out).items())),
        unshared_lookups=sum(len(g["ranked_source_lookups"]) for g in out),
        shared_requests=len(selected),automatic_formation_or_membership_decisions=0,
        protected_validation_labels_accessed=False,production_changed=False,
        upstream_triage_sha256=tr["output_sha256"],upstream_graph_sha256=gr["private_graph_sha256"],
        private_bundles_sha256=dump(w/(OUT+".jsonl.gz"),out))
    (w/(OUT+"-receipt.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

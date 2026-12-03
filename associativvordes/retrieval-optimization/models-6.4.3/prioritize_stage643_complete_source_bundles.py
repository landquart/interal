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


def current_bundle(w, groups):
    """Refresh the existing shared lookup plan against the integrated ledger.

    Reuse the pinned source hints; remove only already documented scopes.
    Every remaining scope must still be represented before calling a group
    fully routed. A route is a lookup hypothesis, not a proof of formation.
    """
    from plan_stage643_shared_formation_graph import plan
    from integrate_stage643_development_ledger import NAME as LEDGER, TRIAGE as CURRENT_TRIAGE
    from select_stage643_observed_representatives import read as read_pinned, obj
    pins=obj(w,LEDGER)["source_digests"]
    active={g["old_model"]:set(g["scopes_awaiting_current_formative_proof"])
            for g in groups if g["first_actual_blocker"]=="earliest_model_documentation_needed"}
    if any(not ids for ids in active.values()):
        raise ValueError("formation blocker without pending scope")
    filtered=[]
    for g in read_pinned(w,CURRENT_TRIAGE,pins["triage"]):
        expected=active.get(g["archival_group"])
        if expected is None:continue
        rows=[r for r in g["pending_development_readings"] if r["scope"] in expected]
        if {r["scope"] for r in rows}!=expected:continue
        filtered.append({**g,"pending_development_readings":rows})
    graph,gr=plan(filtered)
    out,_=bundle(graph,filtered)
    selected={tuple(q["lookup"]) for g in out for q in g["ranked_source_lookups"]}
    counts=dict(sorted(Counter(len(g["ranked_source_lookups"]) for g in out).items()))
    receipt=dict(group_census=len(active),groups_with_source_route_for_every_pending_scope=len(out),
        groups_retained_without_complete_routing=len(active)-len(out),
        groups_missing_complete_pinned_triage=len(active)-len(filtered),
        planned_group_counts_by_lookups=counts,
        distinct_groups_potentially_resolvable_from_one_lookup=counts.get(1,0),
        unshared_lookups=sum(len(g["ranked_source_lookups"]) for g in out),
        shared_requests=len(selected),deduplicated_historical_lookup_requests=gr["deduplicated_historical_lookup_requests"],
        avoided_duplicate_requests_if_run_all_edges=gr["avoided_duplicate_requests_if_run_all_edges"],
        upstream_triage_sha256=pins["triage"],
        source_hints_frozen_not_a_new_dictionary_search=True,
        automatic_formation_or_membership_decisions=0,
        protected_validation_labels_accessed=False,production_changed=False)
    return out,receipt

def run_current(w, destination=None):
    from apply_stage643_directed_formation_delta import derive
    _,_,groups=derive(w)
    out,receipt=current_bundle(w,groups)
    destination=destination or w
    destination.mkdir(parents=True,exist_ok=True)
    name="stage643-current-complete-source-bundles"
    receipt["private_bundles_sha256"]=dump(destination/(name+".jsonl.gz"),out)
    tmp=destination/(name+"-receipt.json.partial")
    tmp.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    tmp.replace(destination/(name+"-receipt.json"))
    print(json.dumps(receipt,sort_keys=True))
    return receipt

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--current",action="store_true",help="Replan against current integrated groups")
    p.add_argument("--out",type=Path,help="Current-plan output directory")
    args=p.parse_args()
    if args.current:run_current(args.work,args.out)
    else:
        if args.out:p.error("--out requires --current")
        run(args.work)

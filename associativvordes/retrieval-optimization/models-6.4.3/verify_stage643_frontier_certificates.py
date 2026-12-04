"""Audit ranking certs against exact replay/prior, without reading any validation labels."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

HEAD="7611080b6fab777279ef50d2a0cf7c06d3723864"
REG="79a140489915c62bdc56cd1d13aa8c921b7f26b3e66f4b0df424bd2f3393fc65"
PRIOR="0433e7e36307e2c239553f8b27f4d1fc81f5b5f93b3c42309228ccbb18656170"
GATE="c6ea11eb2715cfa6ed13134e16825fd0c161dbe7db694532c6fcd64ca263cefc"
RANKS="e40aedb0bf5a93065ce16ac7902d84f0312c0a2be08245be6a3192d5f947425e"
CLOSED="strict_dominance_within_captured_frontier"
LANG={"en","de","fr","es","it","ru"}

def check(c,msg):
    if not c:raise ValueError(msg)

def pinned(p, h, zipped=False):
    data=p.read_bytes()
    if zipped:data=gzip.decompress(data)
    check(sha256(data).hexdigest()==h,f"source digest mismatch: {p.name}")
    return data

def rows(raw):
    return [json.loads(x) for x in raw.splitlines()]

def keyed(seq,k):
    obj={row[k]:row for row in seq}
    check(len(obj)==len(seq),"duplicate identity")
    return obj

def numeric(x):
    return type(x) in (float,int) and math.isfinite(x) and 0<=x<=100

def outside_secondary_review(r, model, floor):
    # Independent static view of the captured external envelope. Unknown and
    # tied upper bounds remain live; lexical/structural disposition is exact.
    counters=Counter()
    for c in r["observed_outside_candidates"]:
        if c["documented_separate_model"] and c["documented_separate_model"]!=model:
            counters["exact_other_model"]+=1
        elif c["every_observed_reading_is_excluded_from_this_model_only"] or c["every_observed_reading_is_grammatical_or_owner_excluded"]:
            counters["explicit_exclusion"]+=1
        else:
            hi=c["exact_source_consolidated_F"][1] if c["exact_source_consolidated_F"] is not None else c["highest_observed_ceiling"]
            check(numeric(hi),"bad outside bound")
            check(hi<floor,"open or tied competitor in claimed strict certificate")
            counters["strictly_lower_upper_bound"]+=1
    check(not r["untriaged_potentially_competitive_outside_spellings"],"untriaged outside competition remains")
    return counters

def audit(registry, latest, prior_rows, rank_rows):
    reg=keyed(registry,"model");prior=keyed(prior_rows,"model");rank=keyed(rank_rows,"model")
    counts=Counter();strict=[];opens=Counter();outside_proofs=Counter();witnesses=[]
    single_archive=Counter(); focused={}
    for k,row in reg.items():
        f=row["current_observed_frontier"]; rep=row["working_representative"]
        l=row["language"]
        check((k,l,row["family"])==(f["model"],f["language"],f["family"]),"frontier identity drift")
        check(row["global_representative_certified"] is False and f["global_inventory_certified"] is False and f["final_representative"] is None,"local certificate promoted globally")
        check(rep==f["incumbent"],"stale incumbent frequency or identity")
        check(l in LANG,"unexpected control language")
        counts[f["status"]]+=1
        if not rep:
            check(f["status"]=="no_current_incumbent" and all(not f[k] for k in ("archive_open","outside_open","newer_open","archive_comparisons","archive_strictly_bounded","outside_compared")),"rank evidence without incumbent")
            continue
        lo,hi=rep["F"];check(numeric(lo) and numeric(hi) and 0<lo<=hi,"invalid incumbent F")
        a=f["archive_open"];o=f["outside_open"];n=f["newer_open"]
        check(len({x["scope"] for x in a})==len(a) and all(x["scope"]!=rep["scope"] for x in a),"duplicate archived challenger or incumbent on challenger list")
        check(f["archive_strictly_bounded"]+len(a)<=f["archive_comparisons"],"lost challenger census")
        for label,seq in (("archive",a),("outside",o),("newer",n)):
            opens[label]+=len(seq)
            for x in seq:
                upper=x.get("upper_F")
                if upper is None:
                    check(label=="newer","unbounded archive/outside challenger advertised as ranked")
                    opens["newer_unknown"]+=1
                else:
                    check(numeric(upper) and upper>=lo,"open challenger violates threshold")
        if f["status"]=="archive_competition_open":
            check(a,"archive-open reason is empty")
            if len(a)==1:
                single_archive[l]+=1
                if not o and not n and f["outside_compared"]>0:
                    c,=a
                    z=focused.setdefault(c["scope"],dict(language=l,word=c["word"],scope=c["scope"],models=[]))
                    check((z["language"],z["word"])==(l,c["word"]),"one proof mapped to different readings")
                    z["models"].append(dict(key=k,incumbent_scope=rep["scope"],incumbent_F_floor=lo,challenger_F_upper=c["upper_F"]))
        elif f["status"]=="outside_competition_open":
            check(not a and o,"outside-open priorities drift")
        elif f["status"]=="newer_intake_competition_open":
            check(not a and not o and n,"newer-open priorities drift")
        elif f["status"]=="archive_frontier_not_captured":
            check(not a and not o and not n and not f["archive_comparisons"],"uncaptured archive mislabeled")
        elif f["status"]=="outside_frontier_not_captured":
            check(not a and not f["outside_compared"],"uncaptured outside frontier mislabeled")
        elif f["status"]==CLOSED:
            check(not a and not o and not n and f["outside_compared"]>0,"closed finite certificate still has a challenger")
            check(k in prior and k in rank,"new local closure has no exact prior proof")
            p=prior[k]; rr=rank[k]
            check(p["status"]=="selected_in_observed_experimental_frontier" and p["global_inventory_certified"] is False,"bad prior certificate")
            check((p["family"],p["language"])==(row["family"],l),"prior family or language changed")
            check((p["representative_scope"],p["representative_lexeme"],p["representative_sense"],p["first_component"],p["word"],p["F"]) == (rep["scope"],rep["lexeme"],rep["sense"],rep["first_component"],rep["word"],rep["F"]),"finite certificate identity or interval changed")
            check(p["archive_competitor_count"]==f["archive_comparisons"] and p["outside_competitor_count"]==f["outside_compared"]==len(rr["observed_outside_candidates"]),"finite certificate comparison census changed")
            check(rr["observed_archive_leaders"]==[[rep["scope"],rep["word"]]] and rr["verified_floor"]==lo and not rr["archive_pending"],"prior ranking no longer proves unique captured winner")
            proof=outside_secondary_review(rr,k,lo)
            outside_proofs.update(proof)
            strict.append(k)
            witnesses.append(dict(language=l,model=k,scope=rep["scope"],outside_examined=f["outside_compared"],archival_examined=f["archive_comparisons"],outside_proofs=dict(sorted(proof.items())),global_inventory_proved=False))
        else:
            raise ValueError("unrecognized frontier reason")
    check(set(strict)==prior.keys(),"legacy finite closure unexpectedly lost; review rather than silently rename")
    check(set(r["language"] for r in reg.values())==LANG,"control language missing")
    check(dict(counts)==latest["current_frontier_status_counts"],"frontier count digest mismatch")
    check(latest["global_representatives_certified"]==0 and latest["working_representatives"]==len(reg)-counts["no_current_incumbent"] and latest["total_bound_models"]==len(reg),"ranking census drift")
    check(sum(r["current_observed_frontier"]["archive_comparisons"] for r in reg.values())==latest["current_frontier_archive_comparisons"] and sum(r["current_observed_frontier"]["archive_strictly_bounded"] for r in reg.values())==latest["current_frontier_archive_strictly_bounded"],"archive proof totals drift")
    return dict(models=len(reg),frontier_status_counts=dict(sorted(counts.items())),unresolved_entries=dict(sorted(opens.items())),
        one_archived_challenger_working_models_by_language=dict(sorted(single_archive.items())),
        isolated_archival_challenger_worklist=sorted(focused.values(),key=lambda z:(-len(z["models"]),z["scope"])),
        isolated_challenger_scope="priority hints only; no new membership, resolved morphology, frequency or final ranking",
        inherited_strict_captured_frontiers=len(strict),outside_typed_discharge_counts=dict(sorted(outside_proofs.items())),certificates=witnesses,
        independent_labels_read=False,final_global_winners_certified=0,production_changed=False,final_acceptance=False)

def run(work, replay):
    gate=json.loads(pinned(work/"stage643-independent-validation-metadata-preflight.json",GATE))
    check(not gate["approved_frozen_external_gate"] and gate["none_of_candidate_or_rating_files_opened"],"independent labels gate not closed")
    latest=json.loads((replay/"receipt.json").read_bytes())
    check(not latest["production_changed"] and latest["working-model-registry_sha256"]==REG,"unapproved replay")
    prior=json.loads(pinned(work/"stage643-selected-working-representatives-20261203.json",PRIOR))
    ranked=rows(pinned(work/"cross-source-model-frontier-ranking.jsonl.gz",RANKS,True))
    report=audit(rows(pinned(replay/"working-model-registry.jsonl.gz",REG,True)),latest,prior["records"],ranked)
    return dict(schema="stage643-open-frontier-certificates-audit/1",snapshot=HEAD,registry_sha256=REG,
        prior_certificate_sha256=PRIOR,captured_ranking_sha256=RANKS,gate_metadata_sha256=GATE,**report)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("work","replay","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    out=run(a.work,a.replay)
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in out.items() if k not in {"certificates"}})

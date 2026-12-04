"""Reconcile development replays and closed-gate metadata; never access label data."""
import argparse, gzip, hashlib, json, math
from collections import Counter, defaultdict
from pathlib import Path
COMMIT="3f711b2b306e15bb7f70239ea5852f677307f133"
CHECKPOINT_PIN="07b6bcc1992b8a629ba128521b2eaedfded3038edd0a5856fab501f99034d7e2"
GATE_PIN="c6ea11eb2715cfa6ed13134e16825fd0c161dbe7db694532c6fcd64ca263cefc"
BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
LANES=("de","en","es","fr","it","ru")
FILES=("archived-group-blockers","working-model-registry")
FORM="earliest_model_documentation_needed"
FREQ="original_lexeme_frequency_unresolved"
NO_ADMIT="no_current_admissibility_proof"
TALLY=("documented_scope_count","total_bound_models","working_representatives",
       "global_representatives_certified","first_blocker_counts")

def check(condition,message):
    if not condition: raise ValueError(message)

def intervals_ok(x):
    return isinstance(x,list) and len(x)==2 and all(type(i) in (float,int) and math.isfinite(i) for i in x) and 0<x[0]<=x[1]<=100

def read_locked(p,pin):
    check(len(pin)==64 and all(c in '0123456789abcdef' for c in pin),"Invalid SHA lock")
    raw=gzip.decompress(p.read_bytes())
    check(hashlib.sha256(raw).hexdigest()==pin,f"{p.name}: does not match frozen checkpoint")
    return [json.loads(s) for s in raw.splitlines()]

def verified_file(path, digest, what):
    with path.open('rb') as f:
        check(hashlib.file_digest(f,'sha256').hexdigest()==digest,f"{what} SHA mismatch")

def run(normal,raw,checkpoint,gate,base):
    verified_file(checkpoint,CHECKPOINT_PIN,"checkpoint receipt")
    verified_file(gate,GATE_PIN,"closed-gate metadata")
    pin=json.loads(checkpoint.read_text()); n=json.loads((normal/"receipt.json").read_text())
    r=json.loads((raw/"receipt.json").read_text()); g=json.loads(gate.read_text())
    verified_file(base,BASE,"base")
    check(g["approved_frozen_external_gate"] is False and g["independent_review_finished"]==0 and
          g["reviewed_closed_scientific_test_available"] is False and g["answer_template_is_blank"] is True and
          g["preflight_allowed_population_estimate"] is False,"Independent gate status is not the expected closed state")
    check(not any(q["production_changed"] for q in (pin,n,r,g)),"Production-change guard")
    check(not pin["protected_validation_accessed"] and g["none_of_candidate_or_rating_files_opened"],"Protected access guard")
    check(n["german_original_source_replayed"] is False and r["german_original_source_replayed"] is True,"Expected actual and metadata-only source replay pair")
    check(all(n[k]==r[k]==pin[k] for k in TALLY), "Receipt counts differ")
    for p in FILES:
        check(n[p+"_sha256"]==r[p+"_sha256"]==pin[p+"_sha256"],f"{p}: digest receipts differ")
        check((normal/(p+".jsonl.gz")).read_bytes()==(raw/(p+".jsonl.gz")).read_bytes(),f"{p}: replay byte mismatch")
    blocks,models=[read_locked(normal/(p+".jsonl.gz"),pin[p+"_sha256"]) for p in FILES]
    check(len(blocks)==n["archival_groups"]==4362 and len({a["old_model"] for a in blocks})==len(blocks),"Archival census drift")
    check(len(models)==pin["total_bound_models"] and len({a["model"] for a in models})==len(models),"Model census drift")
    bc=Counter(a["first_actual_blocker"] for a in blocks)
    check(dict(bc)==n["first_blocker_counts"],"Blocker tally drift")
    by=defaultdict(Counter)
    for a in blocks:
        l=a["language"]; k=a["first_actual_blocker"]
        check(a["not_a_normative_change"] is True and a["open_inventory"] is True,"Unexpected open-inventory guard")
        by[l]["archive_records"]+=1; by[l][k]+=1
        if k in (FREQ,FORM):
            key="scopes_awaiting_typed_frequency_proof" if k==FREQ else "scopes_awaiting_current_formative_proof"
            if len(a[key])==1: by[l]["one_pending_scope_at_"+k]+=1
    fc=Counter()
    for a in models:
        l=a["language"]; f=a["current_observed_frontier"]; st=f["status"]
        check((f["language"], f["family"],f["model"])==(l,a["family"],a["model"]),"Frontier identity drift")
        check(not a["global_representative_certified"] and not f["global_inventory_certified"] and f["final_representative"] is None,"Local winner promoted without closed horizon")
        fc[st]+=1; by[l]["working_model_keys"]+=1; by[l]["frontier_"+st]+=1
        if a["working_representative"] is not None:
            check(intervals_ok(a["working_representative"]["F"]), "A working representative has nonpositive/invalid F")
            by[l]["working_representatives"]+=1
    check(tuple(sorted(by))==LANES, "A controlling language is absent")
    check(dict(fc)==n["current_frontier_status_counts"],"Frontier status drift")
    check(sum(v["working_representatives"] for v in by.values())==pin["working_representatives"],"Working-representative count drift")
    check(pin["global_representatives_certified"]==0,"Cannot certify a global representative on open horizon")
    return dict(checkpoint=COMMIT, covered_control_languages=list(LANES),
                input_digests={k+"_"+s:pin[k+"_"+s] for k in FILES for s in ["sha256"]},
                replay_outputs_byte_equal=True, base_sha256=BASE, development_replay_totals={k:n[k] for k in TALLY},
                by_language=dict(by), first_blocker_semantics="technical archived sets, not count of families",
                rankings_semantics="local working candidates only; even captured-frontier dominance is not global",
                production_changed=False, protected_labels_read=False, independent_gate="closed_not_scored",
                final_acceptance=False, remaining_unproved=["complete admissibility and historical formation","exact lexical frequency and full competing horizon",
                   "frozen independent population and ratings","new 1/5/25/100 scale receipts on same candidate snapshot","all 6.4 criteria on same released snapshot"],
                reported_test_count_from_integration_receipt=pin["tests_passed"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for s in ("normal","raw","checkpoint","gate","base","out"):p.add_argument("--"+s,required=True,type=Path)
    d=vars(p.parse_args()); dest=d.pop("out"); report=run(**d)
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')

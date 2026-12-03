"""Use conservative F bounds to prioritize unresolved same-family model competitors."""
from argparse import ArgumentParser
from collections import defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump

ELIGIBLE={"owner_accepted","prior_owner_working_scope","exact_confirmed_archive_scope"}
NEGATIVE={"owner_excluded","prior_owner_excluded_or_transferred"}

def read(work,p,expected):
    z=gzip.decompress((work/p).read_bytes())
    if sha256(z).hexdigest()!=expected:raise ValueError("source trace mismatch")
    return list(map(json.loads,z.splitlines()))

def classify(q,k,floor,intervals):
    if q["authority"] in NEGATIVE:return "locked_negative_kept_out_of_rank"
    if q["role"]=="base":return "base_not_a_contender"
    if q["documented_model"] and q["documented_model"]!=k:return "proven_other_first_model"
    # This maximum is a ceiling for review prioritization, not an assertion
    # that every spelling-source row is a licensed reading.
    ceiling=q["frequency_F"][1] if q["frequency_F"] else intervals.get((q["language"],q["word"]),100)
    if ceiling<floor:return "ceiling_strictly_below_verified_frequency_floor"
    if q["documented_model"]!=k:return "unbound_first_model_could_affect_result"
    if q["authority"] not in ELIGIBLE:return "unbound_exact_membership_could_affect_result"
    if not q["frequency_F"]:return "member_lacks_exact_lexical_interval"
    return "may_be_frequency_leader_in_observed_subpool"

def run(work):
    intake=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    rawrec=json.loads((work/"raw-frequency-replay-receipt.json").read_text())
    # Use the measured spelling ceilings only for the same pinned observation
    # and never for unregistered words or other case/diacritic alternatives.
    r0=(work/"raw-frequency-profiles-replayed.jsonl.gz").read_bytes()
    raw=gzip.decompress(r0)
    expected=next((rawrec[k] for k in ("replay_sha256","profiles_sha256","scope_profiles_sha256","recomputed_profiles_sha256") if k in rawrec),None)
    if expected is None:raise ValueError("spelling profile digest field missing")
    if sha256(raw).hexdigest()!=expected:raise ValueError("unfrozen spelling profiles")
    words={(x["language"],x["word"]):x["F_spelling_bound"][1] for x in map(json.loads,raw.splitlines())}
    inp=read(work,"integrated-model-scope-evidence.jsonl.gz",intake["scope_sha256"])
    by=defaultdict(list);known=defaultdict(list)
    for q in inp:
        if not q["family"]:continue
        by[q["family"],q["language"]].append(q)
        if q["documented_model"]:known[q["documented_model"]].append(q)
    out=[]
    for k,rs in sorted(known.items()):
        one=rs[0];fl=one["family"],one["language"];floor=max((q["frequency_F"][0] for q in rs if
              q["authority"] in ELIGIBLE and q["frequency_F"] and q["role"]!="base"),default=0)
        frontier=defaultdict(list)
        for x in by[fl]:
            frontier[classify(x,k,floor,words)].append([x["scope"],x["word"]])
        out.append(dict(model=k,family=fl[0],language=fl[1],verified_positive_F_floor=floor,
              archived_family_language_count=len(by[fl]),frontier_candidates_by_reason=frontier,
              horizon_certified_complete=False,final_representative=None))
    report=dict(documentary_model_keys_examined=len(out),positive_floor_groups=sum(x["verified_positive_F_floor"]>0 for x in out),
        within_family_scope_reasons_not_unique_counts=sum(len(v) for x in out for k,v in x["frontier_candidates_by_reason"].items()),
        bounded_out_scope_model_pairs=sum(len(x["frontier_candidates_by_reason"].get("ceiling_strictly_below_verified_frequency_floor",[])) for x in out),
        uniquely_settled_global_representatives=0,output_sha256=dump(work/"model-frequency-frontier-priorities.jsonl.gz",out),
        production_changed=False)
    (work/"model-frequency-frontier-priorities-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)

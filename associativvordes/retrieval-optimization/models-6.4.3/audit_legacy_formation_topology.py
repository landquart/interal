"""Detect literal archived model splits/merges on independently proven exact scopes."""
from argparse import ArgumentParser
from collections import defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,sql,digest,dump

def run(work,member):
    if digest(member)!=MEMBER_LOCK:raise ValueError("scope history differs")
    with sql(member) as d:
        legacy={i:json.loads(p) for i,p in d.execute("SELECT id,document_json FROM archive_evidence")}
    raw=gzip.decompress((work/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    pin=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["reviewed_bindings_sha256"]:raise ValueError("scope manifest differs")
    old_to_new=defaultdict(lambda:defaultdict(list)); new_to_old=defaultdict(lambda:defaultdict(list))
    verified=0
    for a in map(json.loads,raw.splitlines()):
        k=a["scope"].rsplit(":",1)[-1];old=legacy.get(k);new=a["documented_model"]
        if not (old and new and old.get("archived_model")):continue
        if (old["word"],old["language"])!=(a["word"],a["language"]):raise ValueError("changed exact legacy scope")
        g=old["archived_model"]
        c=dict(scope=a["scope"],word=a["word"],language=a["language"],family=a["family"],
             exact_legacy_label=g,independently_documented_model=new,
             current_frozen_model_id=a["old_model"],new_first_component=a["documented_first_component"])
        old_to_new[g][new].append(c);new_to_old[new][g].append(c);verified+=1

    out=[]
    for m,by in sorted(old_to_new.items()):
        if len(by)<2:continue
        group=[r for rs in by.values() for r in rs]
        out.append(dict(reason="historic_aggregate_contains_different_first_models",
            original_group=m,documentary_models=list(sorted(by)),exact_scopes=group,
            already_separated_in_frozen_snapshot=len({x["current_frozen_model_id"] for x in group})==len(by)))
    for m,by in sorted(new_to_old.items()):
        if len(by)<2:continue
        group=[r for rs in by.values() for r in rs]
        out.append(dict(reason="historic_labels_split_the_same_documentary_first_formation",
          original_groups=list(sorted(by)),documentary_model=m,exact_scopes=group,
          already_unified_in_frozen_snapshot=len({x["current_frozen_model_id"] for x in group})==1))
    r=dict(proven_scopes_comparable_to_original_statements=verified,observed_conflicts=len(out),
        conflicts_by_reason={reason:sum(x["reason"]==reason for x in out) for reason in {x["reason"] for x in out}},
        result_sha256=dump(work/"exact-legacy-model-topology-checks.jsonl.gz",out),new_memberships=0,production_changed=False)
    (work/"exact-legacy-model-topology-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print({**r,"cases":[[x["reason"],[y["word"] for y in x["exact_scopes"]]] for x in out]},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member)

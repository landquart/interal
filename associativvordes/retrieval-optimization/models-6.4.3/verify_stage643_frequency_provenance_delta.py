"""Verify a metadata-only frequency provenance repair in fresh development replay outputs."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from apply_stage643_directed_formation_delta import REVIEWED_FREQUENCY_EVIDENCE
from load_stage643_reviewed_frequency_batches import APPROVED
LEGACY_LABEL="archived_corpes_pos_lexical_floor"
BLOCKERS="archived-group-blockers.jsonl.gz"
REGISTRY="working-model-registry.jsonl.gz"

def digest(data):
    return sha256(data).hexdigest()

def line_map(raw,key):
    rows=[json.loads(line) for line in raw.splitlines()]
    result={r[key]:r for r in rows}
    if not rows or len(result)!=len(rows):
        raise ValueError(f"missing or duplicate identifier: {key}")
    return result

def verify(before, after, scope_lane):
    old_blockers=gzip.decompress((before/BLOCKERS).read_bytes())
    new_blockers=gzip.decompress((after/BLOCKERS).read_bytes())
    if old_blockers!=new_blockers:
        raise ValueError("archive blocker output changed")
    old_registry=gzip.decompress((before/REGISTRY).read_bytes())
    new_registry=gzip.decompress((after/REGISTRY).read_bytes())
    old=line_map(old_registry,"model");new=line_map(new_registry,"model")
    if tuple(old)!=tuple(new):
        raise ValueError("registry order or model identity changed")
    hits={};divergent=[]
    for k,r in old.items():
        expect=r.copy()
        scope=(r.get("working_representative") or {}).get("scope")
        lane=scope_lane.get(scope)
        if lane is not None:
            if r.get("frequency_evidence")!=LEGACY_LABEL:
                raise ValueError("comparison baseline does not carry the obsolete label")
            label=REVIEWED_FREQUENCY_EVIDENCE[lane]
            expect["frequency_evidence"]=label
            hits[lane]=hits.get(lane,0)+1
            if label!=LEGACY_LABEL:
                divergent.append(k)
        if expect!=new[k]:
            raise ValueError(f"non-provenance drift or wrong label in {k}")
    old_receipt=json.loads((before/"receipt.json").read_bytes())
    new_receipt=dict(json.loads((after/"receipt.json").read_bytes()))
    if (new_receipt.pop("working-model-registry_sha256")!=digest(new_registry)
          or old_receipt.pop("working-model-registry_sha256")!=digest(old_registry)
          or old_receipt!=new_receipt):
        raise ValueError("replay receipt changed beyond registry metadata digest")
    if not hits or not divergent:
        raise ValueError("comparison lacks any corrected row")
    return dict(schema="stage643-frequency-provenance-only-delta/1",scope="frozen development replay outputs",
        blocker_raw_sha256=digest(old_blockers),before_registry_raw_sha256=digest(old_registry),
        after_registry_raw_sha256=digest(new_registry),registry_models=len(old),reviewed_winner_lane_counts=hits,
        corrected_registry_rows=len(divergent),letters_not_inferred_from_lemma=True,numeric_scores_changed=False,
        member_identities_changed=False,approved_packet_content_changed=False,working_winners_changed=False,
        protected_validation_labels_accessed=False,production_changed=False,final_acceptance=False)

def parse_lanes(work, names):
    lanes={}
    for name in names:
        raw=(work/name).read_bytes()
        pin=digest(raw)
        if pin not in APPROVED:
            raise ValueError("reviewed packet digest not approved")
        lane,_,expected=APPROVED[pin]
        rows=line_map(b"\n".join(json.dumps(r).encode() for r in json.loads(raw)["rows"]),"scope")
        if expected.keys()!=rows.keys() or lanes.keys()&rows.keys():
            raise ValueError("reviewed scope layout disagrees with approved packet")
        lanes.update(dict.fromkeys(rows,lane))
    return lanes

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("before","after","work","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--packet",action="append",required=True)
    a=p.parse_args()
    result=verify(a.before,a.after,parse_lanes(a.work,a.packet))
    a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result)

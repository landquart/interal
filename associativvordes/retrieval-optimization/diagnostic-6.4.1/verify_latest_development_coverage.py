"""Cross-check all registered development rows against frozen search and overlay receipts."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

from explicit_prose_overlay import load_explicit_prose
from explicit_prose_routes import load_frame, POS_MAP
from retrieval import INPUT_PINS, check_pin, open_snapshot, proposal_present

HERE=Path(__file__).parent


def run(inputs):
    frame=load_frame(HERE/"reconciled-800.jsonl.gz")
    with gzip.open(inputs/"frozen.jsonl.gz","rt",encoding="utf-8") as f:
        registered=[r for r in map(json.loads,f) if r["split"]=="development" and r["registered"]]
    if len(registered)!=7108 or len({r["id"] for r in registered})!=7108:
        raise ValueError("Frozen registered scope changed")
    by_id={r["id"]:r for r in frame}
    overlay_dir=HERE/"explicit-prose-results"
    by_spelling=load_explicit_prose(overlay_dir)
    added={h["id"] for h in json.loads((overlay_dir/"receipt.json").read_text())["hits"]}
    checks=defaultdict(Counter)
    with open_snapshot(inputs) as db:
        for r in registered:
            k=tuple(r[i] for i in ("query","language","word"))
            base=proposal_present(db,k)
            m=by_id.get(r["id"])
            if base==(m is not None):
                raise ValueError("Changed baseline for "+r["id"])
            if m and any(m[i]!=r[i] for i in ("family","language","word","lexeme_id","sense_id")):
                raise ValueError("Changed scope for "+r["id"])
            current=base or (m is not None and m["spelling_candidate_after_derivatives"])
            novel=(not current and m is not None
                   and m["archive_status"] not in {"later_exclusion","frequency_only_hold"}
                   and any(p["pos"]==POS_MAP.get(m["pos"]) for p in by_spelling.get(k,())))
            if novel!=(r["id"] in added):
                raise ValueError("Wrong addition census for "+r["id"])
            s=checks[r["language"]]
            s["registered"]+=1
            s["baseline_hits"]+=base
            s["pre_prose_hits"]+=current
            s["prose_hits"]+=novel
            s["final_hits"]+=current or novel
    total=Counter()
    for c in checks.values():
        total.update(c)
    if (total["registered"],total["baseline_hits"],total["pre_prose_hits"],
        total["prose_hits"],total["final_hits"])!=(7108,6308,6587,5,6592):
        raise ValueError("Unexpected coverage")
    return {"by_language":dict(checks),"total":dict(total),"independent_test_used":False,"production_changed":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    a=p.parse_args()
    check_pin(a.inputs/"frozen.jsonl.gz",INPUT_PINS["frozen.jsonl.gz"])
    print(json.dumps(run(a.inputs),ensure_ascii=False,sort_keys=True,indent=2))

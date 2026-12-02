"""Audit the immutable development rows excluded from spelling-coverage scoring."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from retrieval import INPUT_PINS, check_pin, open_snapshot


def run(inputs):
    frame=inputs/"frozen.jsonl.gz"
    check_pin(frame,INPUT_PINS[frame.name])
    with gzip.open(frame,"rt",encoding="utf-8") as f:
        rows=[r for r in map(json.loads,f) if r["split"]=="development"]
    omitted=[r for r in rows if not r["registered"]]
    if (len(rows),len(omitted),len({r["id"] for r in rows}))!=(7651,543,7651):
        raise ValueError("development scope census changed")
    by_language=Counter(); by_status=Counter(); by_source_status=Counter()
    with open_snapshot(inputs) as db:
        for r in omitted:
            a=db.execute("""SELECT family, language, word, lexeme_id, sense_id, split, status, payload
                            FROM archival_diagnostic WHERE id=?""",(r["id"],)).fetchone()
            expected=tuple(r[k] for k in ("language","word","lexeme_id","sense_id","split"))
            if (a is None or a[1:6]!=expected or a[0] is not None or r["family"] is not None
                or r["query"] is not None or r["retrieved"] or r["scientific_label"] is not None):
                raise ValueError("Unregistered row identity or routing changed: "+r["id"])
            by_language[r["language"]]+=1
            by_status[a[6]]+=1
            by_source_status[json.loads(a[7])["source_status"]]+=1
    return {"scope":"unregistered_development_only","rows":len(omitted),"by_language":dict(by_language),
            "by_archive_state":dict(by_status),"by_historical_source_status":dict(by_source_status),
            "no_effective_family_or_query":len(omitted),"included_in_spelling_coverage":0,
            "normative_membership_changed":False,"production_changed":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    print(json.dumps(run(p.parse_args().inputs),ensure_ascii=False,indent=2,sort_keys=True))

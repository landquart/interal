"""Re-evaluate open §17 gates against locked experimental catalog and worklist."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

PINS={
    "experimental-index.sqlite":"328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef",
    "full-carriers.sqlite":"4cbcda9080d0c10cf8dc5fca2fd15301eae8546eb2482b380f77748c8b7e8fc5",
    "validation-worklist.sqlite":"7f4802901e1a0a2a386a33158554baf0f6a9e3a1b8be7e10c2a7decdf73dfb3b",
}
def inspect(root):
    db=sqlite3.connect(":memory:",uri=True)
    for alias,name in zip(("catalog","sources","worklist"),PINS):
        p=root/name
        with p.open("rb") as file:
            if hashlib.file_digest(file,"sha256").hexdigest()!=PINS[name]:
                raise ValueError(f"{name}: source pin mismatch")
        db.execute(f"ATTACH DATABASE ? AS {alias}",(p.resolve().as_uri()+"?mode=ro&immutable=1",))
        if list(db.execute(f"PRAGMA {alias}.quick_check"))!=[("ok",)]:
            raise ValueError(f"{name}: SQLite audit failed")
    query=lambda sql: list(db.execute(sql))
    total=lambda table:query(f"SELECT COUNT(*) FROM {table}")[0][0]
    groups=lambda table,col:dict(query(f"SELECT {col},COUNT(*) FROM {table} GROUP BY 1 ORDER BY 1"))
    for tbl1,tbl2 in (("unit","unit_task"),("candidate","candidate_task")):
        for a,b in (("catalog."+tbl1,"worklist."+tbl2),("worklist."+tbl2,"catalog."+tbl1)):
            if query(f"SELECT id FROM {a} EXCEPT SELECT id FROM {b} LIMIT 1"):
                raise ValueError(f"Incomplete structural task join: {a} -> {b}")
    result={"schema":"interal/6.4/acceptance-review/1","database_pins":PINS,
        "catalog_units":total("catalog.unit"),"catalog_candidate_occurrences":total("catalog.candidate"),
        "dictionary_articles":total("sources.article"),"dictionary_readings":total("sources.reading"),
        "provenance_editions":groups("sources.article","edition"),
        "completed_full_source_carrier_checkpoints":groups("sources.checkpoint","done"),
        "unit_tasks_by_normative_status":groups("worklist.unit_task","normative_status"),
        "recorded_normative_inventory":groups("worklist.known_normative_record","state"),
        "candidate_routes":groups("worklist.candidate_task","route_status"),
        "candidate_next_tasks":groups("worklist.candidate_task","next_task"),
        "reading_identity_states":groups("worklist.source_reading_identity","canonical_identity_status"),
        "recorded_model_states":groups("worklist.model_audit","status"),
        "authoritative_decisions_in_snapshot":groups("catalog.decision","eligibility"),
        "independent_quality_under_current_policy":"not established by the catalog or replay",
        "production_changed":False,"stage64_complete":False}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args()
    buf=json.dumps(inspect(a.root),ensure_ascii=False,indent=2)+"\n"
    if a.out:a.out.write_text(buf,encoding="utf-8")
    print(buf,end="")
if __name__=="__main__":
    main()

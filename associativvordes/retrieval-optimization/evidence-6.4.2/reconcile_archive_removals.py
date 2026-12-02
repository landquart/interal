"""Rebind exact removed scopes to their documented Stage 1.1 removal reason."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256,file_digest
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile
from intake_stage642 import dump

PIN="1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72"

def run(evidence,archive,root):
    with archive.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=PIN:raise ValueError("unrecognized Stage 1.1 snapshot")
    with ZipFile(archive) as z:
        a="database/decisions.jsonl"; raw=z.read(a)
        mp=json.loads(z.read("database/SHA256SUMS.json"))
        if sha256(raw).hexdigest()!=mp["decisions.jsonl"]:raise ValueError("Stage 1.1 decisions changed")
    by=defaultdict(list)
    for i,r in enumerate(map(json.loads,raw.splitlines()),1):
        if r["working_decision"]=="excluded_from_working_register":by[r["membership_id"]].append((i,r))
    rows=[]
    with sqlite3.connect(evidence.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,k,l,w,u,s,p,f,t,n in db.execute("""SELECT x.development_id,x.archive_id,x.language,x.word,x.lexeme,x.sense,
                      a.pos,a.family_label,a.archive_status,a.archive_line
              FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
              WHERE x.linkage='source_bound_live_family_unassigned' ORDER BY x.development_id"""):
            ((line,r),)=by[i]
            if str(r["locator"]["source_record_id"])!=k or r["gold_label"] is not None:
                raise ValueError(f"{i}: archive meaning or identity mismatch")
            lane=r["exclusion_class"]
            current={
             "frequency_only":"no_frequency_recalculation_prior_membership_evidence_retained",
             "provisional_form_screen":"provisional_boundary_screen_must_not_be_treated_as_proven_negative",
             "author_scope_or_archived":"prior_scope_exclusion_preserved",
            }[lane]
            rows.append({"id":i,"archive_label":f,"effective_family_unassigned":True,"language":l,"word":w,
                         "lexeme_id":u,"sense_id":s,"pos":p,"stage02":{"status":t,"id":k,"line":n},
                         "stage11":{"decision_id":r["id"],"class":lane,"source_pin":PIN,"line":line,"reason":r["reason"]},
                         "decision_handling":current,"reattached_to_working_register":False,"frequency_changed":False})
    counts=dict(Counter(x["stage11"]["class"] for x in rows))
    if counts!={"frequency_only":30,"provisional_form_screen":76,"author_scope_or_archived":2}:
        raise ValueError(counts)
    report={"scope":"unassigned exact archived development registrations","count":len(rows),"classes":counts,
            "decisions_sha256":mp["decisions.jsonl"],"output_uncompressed_sha256":dump(root/"archive-removal-reasons-108.jsonl.gz",rows),
            "candidate_memberships_changed":0,"frequency_changed":False,"production_changed":False,"closed_test_used":False}
    (root/"archive-removal-reasons-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("evidence","stage11","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.evidence,a.stage11,a.out)

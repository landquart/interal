"""Generate an evidence inventory without promoting candidate pairs or reusing closed labels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from zipfile import ZipFile


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def dump(path, rows):
    data=b"".join((canonical(r)+"\n").encode() for r in rows)
    path.write_bytes(gzip.compress(data,mtime=0))
    return sha256(data).hexdigest()


def checks(path, pin):
    from retrieval import check_pin
    check_pin(path,pin)


def work(diag, inputs, accepted, out):
    sys.path.insert(0,str(diag))
    from retrieval import open_snapshot, INPUT_PINS
    from reconcile_archives import stage02_records
    from romance_native_overlay import load_romance
    from explicit_prose_overlay import load_explicit_prose
    from finalize_stage641 import run as replay641
    record=out/"parent-replay";replay641(inputs,diag/"romance-native-results",record)
    p=json.loads((record/"final-development-receipt.json").read_text())
    if p["totals"]["final_hits"]!=6597 or (record/"final-development-800.jsonl.gz").read_bytes()!=(diag/"final-development-800.jsonl.gz").read_bytes():
        raise ValueError("6.4.1 handoff failed replay")
    source_accepted,table_pin=stage02_records(accepted)
    exact_table=Counter((row["language"],row["current_status"]) for row,_ in source_accepted.values())
    redo_archive=diag/"redo567"/"verified.zip"
    redo_pin="b5dab0b34de2816515d6519df1955889d21707c9f2fda8b3e03ae0510e20befc"
    checks(redo_archive,redo_pin)
    with ZipFile(redo_archive) as z:
        redo={r["id"]:r for r in map(json.loads,z.read("results/audit-567.jsonl").splitlines())}
    if len(redo)!=567 or any(r["scientific_label"] is not None for r in redo.values()):
        raise ValueError("Invalid 567 diagnostic ledger")
    parent={r["id"]:r for r in map(json.loads,gzip.decompress((record/"final-development-800.jsonl.gz").read_bytes()).splitlines())}
    first_owner=json.loads((diag/"owner-pagn-decisions.json").read_text())["decisions"]
    second_owner=json.loads((diag/"owner-exact-reading-decisions.json").read_text())["entries"]
    documents=json.loads((diag/"provisional-documentary-review.json").read_text())["entries"]
    for row in first_owner+second_owner+documents:
        if any(row[k]!=parent[row["id"]][k] for k in ("family","language","lexeme_id","sense_id","word")):
            raise ValueError("Newer exact decision is not bound to 6.4.1 scope")
    tables=("proposal","owner_proposal","chain.delta","glemm.delta")
    with open_snapshot(inputs) as db:
        authority=[dict(zip(("id","entry_id","family","language","word","lexeme_id","sense_id","status","decision","entry"),(*r[:8],json.loads(r[8]),json.loads(r[9]))))
            for r in db.execute("""SELECT d.id,d.entry_id,d.family_id,e.language,e.word,e.lexeme_id,e.sense_id,d.status,d.payload,e.payload
                FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id ORDER BY d.id""")]
        if len(authority)!=103 or any(not r["sense_id"] or not r["lexeme_id"] for r in authority):
            raise ValueError("Owner scope inventory mismatch")
        if len({tuple(r[k] for k in ("family","language","lexeme_id","sense_id")) for r in authority})!=103:
            raise ValueError("Repeated exact owner scope")
        counts={t:db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}
        meta=[dict(zip(("source","artifact_id","sha256","scope"),r)) for r in db.execute("SELECT * FROM source ORDER BY name")]
        prevs=Counter((r[0],r[1],r[2]) for r in db.execute(
            "SELECT authority,eligibility,working_membership FROM catalog_decision"))
        batch=[]
        for i,b,f,l,w,u,s,h in db.execute("""SELECT v.scope_id,v.status,d.family,d.language,d.word,d.lexeme_id,d.sense_id,v.payload
                FROM batch_review_state v JOIN archival_diagnostic d ON d.id=v.scope_id AND d.split='development'
                ORDER BY v.scope_id"""):
            r=redo.get(i)
            if r is not None and (r["language"],r["word"],r["lexeme_id"],r["sense_id"])!=(l,w,u,s):
                raise ValueError("567 audit identity mismatch")
            if i in parent and (parent[i]["language"],parent[i]["word"],parent[i]["lexeme_id"],parent[i]["sense_id"])!=(l,w,u,s):
                raise ValueError("Parent diagnostic identity mismatch")
            batch.append({"id":i,"family":f,"language":l,"word":w,"lexeme_id":u,"sense_id":s,
                          "prior_batch_class":b,"prior_batch_evidence":json.loads(h),
                          "redo567_reason":r["reason"] if r else None,"stage641":parent.get(i)})
    if len(batch)!=654 or sum(r["id"] in redo for r in batch)!=567:
        raise ValueError("Stage64/redo567 coverage mismatch")
    candidate_counts={**counts,"de_ru_prose":len(load_explicit_prose(diag/"explicit-prose-results")),
                      "es_native_prose":len(load_romance(diag/"romance-native-results"))}
    receipt={
      "schema":"interal/6.4.2/evidence-intake/1","parent_commit":"5d1e6b4921c449732d41eee2c860d0dcd16363f2",
      "candidate_census_not_memberships":candidate_counts,
      "stage02_rows_by_status_and_language":[[a,b,n] for (a,b),n in sorted(exact_table.items())],
      "stage02_table_sha256":table_pin,"immutable_source_catalog":meta,
      "previous_catalog_counts":[[a,b,c,n] for (a,b,c),n in sorted(prevs.items())],
      "source_owner_decision_counts":dict(Counter(r["status"] for r in authority)),
      "batch_rows":len(batch),"batch_classes":dict(Counter(r["prior_batch_class"] for r in batch)),
      "redo567_rows":len(redo),"redo567_overlap_with_stage641_800":len(set(redo)&set(parent)),
      "stage641_owner_correspondence_rows":len(first_owner),"stage641_owner_exact_readings":len(second_owner),
      "stage641_documentary_rows":len(documents),"new_membership_decisions":0,"closed_test_used":False,"production_changed":False,
    }
    out.mkdir(parents=True,exist_ok=True)
    receipt["authority_inventory_sha256"]=dump(out/"scoped-owner-decisions.jsonl.gz",authority+first_owner+second_owner)
    receipt["batch_intake_sha256"]=dump(out/"batch-intake-654.jsonl.gz",batch)
    (out/"intake-receipt.json").write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in receipt.items() if k not in ("immutable_source_catalog","stage02_rows_by_status_and_language")},ensure_ascii=False))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("diag","inputs","accepted","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    work(a.diag,a.inputs,a.accepted,a.out)

"""Lossless review partition based on exact, prior authority rather than spellings."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from intake_stage642 import dump


def apply(diag, inputs, accepted, out):
    sys.path.insert(0,str(diag))
    from retrieval import open_snapshot
    from exact_archive import read_archive
    from reconcile_archives import match_fields, stage02_records, sha
    locked_archive,stage02_pin=stage02_records(accepted)
    root=out/"intake"
    body=gzip.decompress((root/"batch-intake-654.jsonl.gz").read_bytes())
    summary=json.loads((root/"intake-receipt.json").read_text())
    if sha256(body).hexdigest()!=summary["batch_intake_sha256"]:
        raise ValueError("Invalid intake checksum")
    batch=list(map(json.loads,body.splitlines()))
    with open_snapshot(inputs) as db:
        archives={a["id"]:a for a in read_archive(diag/"archive-ledger",db)}
        aliases={q:(json.loads(a) if a else []) for q,a in db.execute(
            "SELECT id,json_extract(payload,'$.previous_labels') FROM query_metadata")}
        for b in batch:
            if b["id"] in archives:
                continue
            row=db.execute("""SELECT family, language, word, lexeme_id, sense_id, payload
                              FROM archival_diagnostic WHERE id=? AND split='development'""",(b["id"],)).fetchone()
            if row is None or tuple(b[k] for k in ("family","language","word","lexeme_id","sense_id"))!=row[:5]:
                raise ValueError("Candidate for reopening changed scope")
            payload=json.loads(row[-1]); source_id=payload["locator"]["source_record_id"]
            candidate=locked_archive.get(source_id)
            if candidate is None:
                continue
            blocked=db.execute("""SELECT 1 FROM owner_decision d JOIN owner_entry e ON d.entry_id=e.id
                         WHERE d.family_id=? AND e.language=? AND e.lexeme_id=? AND e.sense_id=?
                         AND d.status='excluded' LIMIT 1""",(row[0],row[1],row[3],row[4])).fetchone()
            if blocked:
                continue
            query=b["family"].replace(":family:",":element:",1)
            doc,line=candidate
            mismatches,annotation=match_fields({**b,"gloss":payload["gloss"],"pos":b["prior_batch_evidence"]["pos"]},
                                      doc,source_id,aliases.get(query,[]),allow_editorial=True)
            if mismatches:
                continue
            archives[b["id"]]={**{k:b[k] for k in ("id","family","language","word","lexeme_id","sense_id")},
                     "status":"stage02_archived_confirmation","query":query,"editorial_word_annotation":annotation,
                     "source":{"record_id":source_id,"table":"registry_final.tsv","table_sha256":stage02_pin,
                               "line":line,"family_label":doc["family"],"word":doc["word"],
                               "formal_chain_sha256":sha(doc["formal_chain"].encode()),"sources":doc["sources"]}}
    reviews={v["id"]:v for v in json.loads((diag/"provisional-documentary-review.json").read_text())["entries"]}
    owner={v["id"]:v for v in json.loads((diag/"owner-exact-reading-decisions.json").read_text())["entries"]}
    built=[]
    for b in batch:
        a=archives.get(b["id"]); d=reviews.get(b["id"]); u=owner.get(b["id"])
        for x in (a,d,u):
            if x is not None and any(x[k]!=b[k] for k in ("language","word","lexeme_id","sense_id")):
                raise ValueError("Incorrect exact authority or documentary linkage")
        p=b["prior_batch_evidence"]
        if a is not None and a["status"] in ("stage02_archived_confirmation","existing_owner_route","later_exclusion"):
            priority={"stage02_archived_confirmation":"carry_prior_archive_confirmation",
                      "existing_owner_route":"carry_prior_owner_confirmation",
                      "later_exclusion":"carry_prior_exclusion"}[a["status"]]
        elif u is not None and u["outcome"]=="owner_rejected":
            priority="carry_new_exact_owner_exclusion"
        elif a is not None and a["status"]=="frequency_only_hold":
            priority="recheck_evidence_separately_from_frequency"
        elif d is not None:
            priority="documentary_review_ready" if d["classification"]=="documentary_supported_exact_spelling_ipm" else "documentary_reading_or_form_pending"
        else:
            priority="reopen_source_link_before_review"
        built.append({**{k:b[k] for k in ("id","family","language","word","lexeme_id","sense_id","prior_batch_class")},
                      "branch_id":p["branch_id"],"correspondence":p["proposed_correspondence"],"pos":p["pos"],
                      "priority":priority,"archive_route":a,"documentary_review":d,"new_exact_owner_annotation":u})
    count=Counter(x["priority"] for x in built)
    ncarried=sum(n for k,n in count.items() if k.startswith("carry"))
    if len(built)!=654 or len({x["id"] for x in built})!=654 or not 597<=ncarried<=609:
        raise ValueError(f"Exact prior authority census changed: {ncarried}")
    digest=dump(out/"prior-authority-and-review-654.jsonl.gz",built)
    receipt={"status":"work_in_progress","new_memberships":0,"all_rows":654,"prior_decisions_preserved":ncarried,
             "research_queue":654-ncarried,"priorities":dict(count),"sha256":digest,"production_changed":False}
    (out/"partition-receipt.json").write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(receipt)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("diag","inputs","accepted","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    apply(a.diag,a.inputs,a.accepted,a.out)

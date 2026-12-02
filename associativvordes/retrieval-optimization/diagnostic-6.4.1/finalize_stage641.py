"""Reproduce the 6.4.1 development handoff and audit scoped invariants."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path

from exact_archive import read_archive, scope
from explicit_prose_overlay import load_explicit_prose
from explicit_prose_routes import HERE, POS_MAP, encode, load_frame
from lookup import FamilyLookup, owner_scope_decisions
from owner_exact_reading import load_owner_exact_readings
from provisional_review import load_review
from retrieval import check_pin, open_snapshot, proposal_present, INPUT_PINS
from romance_native_overlay import FIELD, load_romance


def unresolved_reason(g, newly_attested):
    if g["archive_status"]=="later_exclusion":
        return "authoritative_exclusion_not_a_retrieval_fix"
    if g["archive_status"]=="frequency_only_hold":
        return "frequency_hold_not_a_retrieval_fix"
    if g["archive_status"]=="stage11_provisional_evidence":
        return "provisional_reading_not_newly_approved"
    if g["source_scan_state"]=="exact_title_not_found_in_replayed_editions" and not newly_attested:
        return "no_exact_head_in_replayed_editions"
    return "no_admissible_exact_path_in_replayed_editions"


def run(inputs, romance, output):
    check_pin(inputs/"frozen.jsonl.gz",INPUT_PINS["frozen.jsonl.gz"])
    frame=load_frame(HERE/"reconciled-800.jsonl.gz")
    miss={r["id"]:r for r in frame}
    with gzip.open(inputs/"frozen.jsonl.gz","rt",encoding="utf-8") as f:
        registered=[r for r in map(json.loads,f) if r["split"]=="development" and r["registered"]]
    if len(registered)!=7108 or len({r["id"] for r in registered})!=7108:
        raise ValueError("Frozen development scope mismatch")
    old_plus=load_explicit_prose(HERE/"explicit-prose-results")
    rom=load_romance(romance)
    experiment=json.loads((romance/"receipt.json").read_text())
    newly_attested={k for row in experiment["editions"].values() for k in row["newly_attested_exact_head_and_pos"]}
    snapshot_receipt=json.loads((HERE/"receipt.json").read_text())
    cp=HERE/"confirmed-routes.jsonl"; np=HERE/"native-candidates.jsonl.gz"
    check_pin(cp,snapshot_receipt["output_pins"][cp.name])
    check_pin(np,snapshot_receipt["candidate_archive_sha256"])
    with open_snapshot(inputs) as db, cp.open(encoding="utf-8") as c, gzip.open(np,"rt",encoding="utf-8") as n:
        archive=read_archive(HERE/"archive-ledger",db)
        documents=load_review(HERE/"provisional-documentary-review.json",db)
        exact=load_owner_exact_readings(HERE/"owner-exact-reading-decisions.json",documents)
        confirmed=list(map(json.loads,c)); candidates=list(map(json.loads,n)); decisions=list(owner_scope_decisions(db))
        kw=dict(archived=archive,decisions=decisions,documentary_review=documents,owner_exact_readings=exact,explicit_prose=old_plus)
        before=FamilyLookup(db,confirmed,candidates,**kw)
        after=FamilyLookup(db,confirmed,candidates,romance_native=rom,**kw)
        archives={r["id"]:r for r in archive}
        if set(archives)!=set(miss):
            raise ValueError("Archive scope changed")
        lang=defaultdict(Counter); role=defaultdict(Counter); ledger=[]; causes=Counter()
        hits=[]; blocked_rows=0
        for r in registered:
            k=tuple(r[i] for i in ("query","language","word"))
            base=proposal_present(db,k); g=miss.get(r["id"])
            if base==(g is not None):raise ValueError("Baseline / registry mismatch")
            prior=base; added=False
            if g is not None:
                sk=scope(archives[r["id"]])
                if sk!=(k[0],r["family"],k[1],k[2],r["lexeme_id"],r["sense_id"]):
                    raise ValueError("Exact scope mismatch")
                expected=POS_MAP.get(g["pos"])
                for args in (sk,(*sk[:-1],"audit:wrong-reading"),sk[:4]):
                    old=before.lookup(*args);new=after.lookup(*args)
                    witnesses=new.pop(FIELD)
                    if old!=new:
                        raise ValueError("Overlay changed the experimental or authoritative baseline")
                status=g["archive_status"]
                admissible=status not in {"later_exclusion","frequency_only_hold"}
                prior=g["spelling_candidate_after_derivatives"] or (
                    admissible and any(x["pos"]==expected for x in old_plus.get(k,())))
                added=not prior and admissible and any(x["pos"]==expected for x in witnesses)
                if status=="later_exclusion" and witnesses:
                    raise ValueError("Archived exclusion leaked into overlay")
                blocked_rows+=status=="later_exclusion"
                if added:hits.append(r["id"])
                reason=("previous_experimental_route" if prior else
                        "native_edition_documented_route" if added else
                        unresolved_reason(g,r["id"] in newly_attested))
                causes[reason]+=1
                ledger.append({**g,"complete_spelling_route":bool(prior or added),
                               "new_native_edition_candidate":bool(added),
                               "new_native_exact_head_and_pos":r["id"] in newly_attested,
                               "frozen_role":r["role"],"final_development_diagnostic":reason})
            for counters in (lang[r["language"]],role[r["role"] or "unassigned"]):
                counters["registered"]+=1
                counters["baseline_hits"]+=base
                counters["before_native_editions"]+=prior
                counters["native_edition_hits"]+=added
                counters["final_hits"]+=prior or added
        totals=Counter()
        for v in lang.values():totals.update(v)
        if (len(ledger),totals["baseline_hits"],totals["before_native_editions"],blocked_rows)!=(800,6308,6592,13):
            raise ValueError("Handoff census changed")
    output.mkdir(parents=True,exist_ok=True)
    data=b"".join((encode(r)+"\n").encode() for r in sorted(ledger,key=lambda v:v["id"]))
    (output/"final-development-800.jsonl.gz").write_bytes(gzip.compress(data,mtime=0))
    receipt={"scope":"frozen_registered_development_only","cases":len(ledger),"totals":dict(totals),
             "by_language":dict(lang),"by_role":dict(role),"all_case_outcomes":dict(causes),
             "remaining_archive_states":dict(Counter(r["archive_status"] for r in ledger if not r["complete_spelling_route"])),
             "tested_exact_scopes":800,"tested_wrong_sense":800,"tested_without_scope":800,
             "archived_exclusion_controls":blocked_rows,"new_scope_ids":sorted(hits),
             "final_registry_uncompressed_sha256":sha256(data).hexdigest(),
             "independent_test_used":False,"normative_membership_changed":False,"production_changed":False}
    payload=json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n"
    (output/"final-development-receipt.json").write_text(payload,encoding="utf-8")
    print(payload,end="")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("inputs","romance","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.inputs,a.romance,a.out)

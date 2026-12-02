"""Experimental, exact-ID replay of existing archive authority; not candidate generation."""
from collections import Counter
import gzip
import json
from pathlib import Path
import re

from retrieval import check_pin

STATES = frozenset(("stage02_archived_confirmation", "existing_owner_route",
                    "later_exclusion", "frequency_only_hold", "stage11_provisional_evidence"))
PIN = "5a17f31b5ec924aa42f8396b123789c1fbd6fa620ec2639e044e17de6dc482b7"
POSITIVE = "stage02_archived_confirmation"
SHA = re.compile(r"[a-f0-9]{64}")

def scope(row):
    return tuple(row[k] for k in ("query", "family", "language", "word", "lexeme_id", "sense_id"))

def read_archive(path, db):
    """Fail closed on mismatched provenance, scope, or overridden authority."""
    receipt = json.loads((path / "receipt.json").read_text(encoding="utf-8"))
    data = path / "routes.jsonl.gz"
    if receipt["route_pin"] != PIN or not receipt["reconciliation_complete"]:
        raise ValueError("Unrecognized archive snapshot")
    check_pin(data, PIN)
    decisions = {}
    for family, language, word, lexeme_id, sense_id, id_, status in db.execute("""
        SELECT d.family_id,e.language,e.word,e.lexeme_id,e.sense_id,d.id,d.status
        FROM owner_decision d JOIN owner_entry e ON d.entry_id=e.id
        WHERE d.status IN ('eligible','excluded')
    """):
        decisions.setdefault((family,language,word,lexeme_id,sense_id),{})[id_] = status
    by_id, scopes = {}, set()
    with gzip.open(data,"rt",encoding="utf-8") as file:
        for row in map(json.loads,file):
            state = row["status"]
            ident = scope(row)
            if (state not in STATES or row["id"] in by_id or ident in scopes or not all(ident)
                or row["family"].replace(":family:",":element:",1) != row["query"]):
                raise ValueError("Incomplete, ambiguous or invalid archive route")
            found = db.execute("""SELECT family, language, word, lexeme_id, sense_id, split, payload
                FROM archival_diagnostic WHERE id=?""",(row["id"],)).fetchone()
            if found is None or found[1:5] != ident[2:] or found[5] != "development":
                raise ValueError("Archive source identity mismatch: "+row["id"])
            payload=json.loads(found[6])
            if row["family"] != found[0] and row["family"] != payload.get("family_label_id"):
                raise ValueError("Unknown archived family: "+row["id"])
            current=decisions.get(ident[1:],{})
            if state in ("later_exclusion","existing_owner_route"):
                required="excluded" if state=="later_exclusion" else "eligible"
                if not row.get("decision_ids") or any(current.get(i)!=required for i in row["decision_ids"]):
                    raise ValueError("Current decision binding mismatch: "+row["id"])
            if state==POSITIVE:
                source=row.get("source",{})
                if ("excluded" in current.values() or row.get("mismatch")!=[] or
                    source.get("table")!="registry_final.tsv" or not source.get("sources") or
                    not SHA.fullmatch(source.get("formal_chain_sha256","")) or
                    source.get("record_id")!=payload.get("locator",{}).get("source_record_id") or
                    not isinstance(source.get("line"),int) or source["line"]<1):
                    raise ValueError("Unproven positive source route: "+row["id"])
            scopes.add(ident);by_id[row["id"]]=row
    if len(by_id)!=800 or dict(Counter(x["status"] for x in by_id.values()))!=receipt["counts"]:
        raise ValueError("Incomplete archive ledger")
    return list(by_id.values())

def existing_archive_paths(rows):
    return [dict(row) for row in rows if row["status"]==POSITIVE]

def exact_route(status, rows):
    """Spelling lookup returns options; exact lookup returns only a fingerprinted prior record."""
    if status != POSITIVE:
        return None
    positives=existing_archive_paths(rows)
    if len(positives)!=1:
        raise ValueError("Expected one exact prior archive route")
    return positives[0]

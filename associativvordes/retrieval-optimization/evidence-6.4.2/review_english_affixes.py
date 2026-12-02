"""Finite adjudications after the English exact-affix screen."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

# Sources are exact dictionary reading slots + the finite archived seed record.
# The definition gate is not proof of which homonym or sense was selected.
READINGS={
 "unalteredness":("confirmed_documentary","Explicit unaltered + ness, with the gloss expressly naming the unchanged state."),
 "corpseless":("confirmed_documentary","The new article expressly refers to presence/absence of a dead body, as in the anchored corpse reading."),
 "creedless":("insufficient_evidence","The archived creed seed is a specific confession of faith; the target's general wording does not uniquely bind that sense."),
 "recourseless":("insufficient_evidence","The archived act of seeking assistance and the target's means of help are not automatically the same reading."),
 "databaseless":("confirmed_documentary","The exact glossary states absence of a database; the template retains the entire certified data/base compound, not the unrelated date homograph."),
 "traditionless":("insufficient_evidence","Absence of general customs is not unambiguously the prior archived sense predanie; needs the exact branch of the head noun."),
 "benefitless":("insufficient_evidence","The general or institutional senses of benefit are not resolved by the wording without benefits."),
 "ferruginously":("confirmed_documentary","The manner adverb preserves all of ferruginous, with the definition explicitly identifying the adjective."),
 "lumenless":("insufficient_evidence","The article does not bind the measurement unit rather than the anatomical or geometric lumen; bare gloss is ambiguous."),
 "marvelousness":("confirmed_documentary","The exact single noun reading directly identifies the quality of being marvelous and retains that whole certified adjective."),
 "requestable":("confirmed_documentary","The explicit verbal base is request to ask for, not the separate nominal head."),
 "correctionless":("confirmed_documentary","One absence reading, with the correction process named and the complete originally verified base retained."),
 "segmentally":("confirmed_documentary","The only recorded manner construction names the same adjective segmental. The historical segment component is unchanged."),
 "abstainable":("insufficient_evidence","The broad passive definition does not bind the archived voting-abstention sense in particular."),
 "detainable":("confirmed_documentary","The exact passive definition binds the approved hold back reading of the verb detain; the local spelling and its documentary base stay intact."),
}

def run(root):
    path=root/"exact-affix-candidates.jsonl.gz";data=gzip.decompress(path.read_bytes())
    proof=json.loads((root/"exact-affix-gate-receipt.json").read_text())
    if sha256(data).hexdigest()!=proof["candidate_output_sha256"]:raise ValueError("unrecognized gate result")
    verified=[];seen=set()
    with sqlite3.connect((root/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for x in map(json.loads,data.splitlines()):
            record=x["evidence_route"]["seed"]["source_record_id"]
            slot=x["source_reading"]
            key=x["language"],x["query"],x["word"],slot["archive_sha256"],slot["line"],slot["slot"]
            if key in seen:raise ValueError("duplicate exact source decision")
            seen.add(key)
            (b,)=db.execute("SELECT document_json FROM archive_evidence WHERE id=?",(record,)).fetchone()
            a=json.loads(b)
            if a["current_status"]!="confirmed" or not a["formal_chain"] or not a["sources"]:raise ValueError("invalid anchor")
            status,analysis=READINGS[x["word"]]
            verified.append({**x,"evidence_status":status,"adjudication":analysis,
             "archived_anchor":{"record_id":record,"word":a["word"],"pos":a["pos"],"reading":a["sense"],
                  "formal_chain_sha256":sha256(a["formal_chain"].encode()).hexdigest(),"source_refs":a["sources"]},
             "stable_registry_id_assigned":False,"published_membership_changed":False,"frequency_status":"not_changed_or_assigned"})
    if set(READINGS)!={x["word"] for x in verified}:raise ValueError("incomplete scope")
    r={"reviewed_candidate_scope":len(verified),"status":"finite_affix_review_stage_open",
       "evidence_dispositions":dict(Counter(x["evidence_status"] for x in verified)),
       "uncompressed_sha256":dump(root/"english-affix-reading-decisions.jsonl.gz",verified),
       "published_memberships_changed":0,"production_changed":False}
    (root/"english-affix-reading-decisions-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

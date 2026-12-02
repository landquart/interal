"""Build a working-only owner boundary receipt from an explicitly supplied reply.

The operator first verifies that the reply came from the project owner and
interprets it. The public artifact stores its SHA-256 provenance, not private
account identifiers or chat text. No assistant recommendation is input authority.
"""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
from intake_stage642 import dump

H=re.compile(r"[a-f0-9]{64}\Z")
def run(work,response):
    packet=work/"pending-owner-boundaries-642.json"
    proposed=json.loads(packet.read_text())
    if any(g["owner_decision"] is not None for g in proposed["groups"]):
        raise ValueError("the packet must not itself carry authority")
    archived=gzip.decompress((work/"archive-boundary-addendum-9.jsonl.gz").read_bytes())
    if sha256(archived).hexdigest()!=proposed["source_review_sha256"]:raise ValueError("working evidence changed")
    scope={}
    for g in proposed["groups"]:
        for r in g["exact_scopes"]:
            k=r["word"]
            if k in scope:raise ValueError("scope title used for multiple target IDs")
            scope[k]=g["family"],r
    data=json.loads(response.read_text())
    if data.get("owner_reply_confirmed") is not True or not H.fullmatch(data.get("reply_provenance_sha256","")):
        raise ValueError("verified original owner answer and proof hash required")
    decisions=data.get("accept_current_boundary")
    if not isinstance(decisions,dict) or set(decisions)-set(scope) or any(type(v) is not bool for v in decisions.values()):
        raise ValueError("provide explicit yes/no for verified original reading(s) only")
    if not decisions:raise ValueError("no new decision to record")
    reasons=data.get("owner_reason_by_word",{})
    allowed_reasons={"not_a_derivative"}
    if not isinstance(reasons,dict) or set(reasons)-set(decisions) or any(v not in allowed_reasons or decisions[k] for k,v in reasons.items()):
        raise ValueError("invalid or contradictory user-provided reason")
    result_file=work/"owner-boundary-response-642.jsonl.gz"
    result_receipt=work/"owner-boundary-response-642-receipt.json"
    if result_file.exists()!=result_receipt.exists():raise ValueError("partial owner receipt, recover earlier exact provenance")
    old={}
    if result_file.exists():
        z=gzip.decompress(result_file.read_bytes())
        check=json.loads(result_receipt.read_text())
        if sha256(z).hexdigest()!=check["uncompressed_sha256"]:raise ValueError("existing owner scope receipt changed")
        for r in map(json.loads,z.splitlines()):
            expected=scope[r["word"]]
            if r["evidence_archive_sha256"]!=proposed["source_review_sha256"] or (r["family"],r["lexeme_id"],r["sense_id"])!=(expected[0],expected[1]["lexeme_id"],expected[1]["sense_id"]):
                raise ValueError("existing owner provenance targets another scope")
            old[r["word"]]=r
    for word,choice in sorted(decisions.items()):
        f,r=scope[word]
        if r["documentary_result"]!="unresolved_national_boundary" or r["authoritative_resolution_changed"]:
            raise ValueError("reply would overwrite previously established evidence")
        if word in old:
            if old[word]["accept_current_boundary"] is not choice:
                raise ValueError("supersession needs a separately verified explicit replacement decision")
            continue
        old[word]={"word":word,"family":f,"language":r["language"],"lexeme_id":r["lexeme_id"],"sense_id":r["sense_id"],
            "archive_member_id":r["archive_member"],"accept_current_boundary":choice,
            "owner_reason_code":reasons.get(word),
            "experimental_membership_research_status":(
                "owner_accepted_exact_national_correspondence" if choice
                else "owner_excluded_not_a_derivative" if reasons.get(word)=="not_a_derivative"
                else "owner_excluded_exact_national_correspondence"),
            "provenance_sha256":data["reply_provenance_sha256"],"evidence_archive_sha256":proposed["source_review_sha256"],
            "authority_status":"explicit_owner_choice_working_scope_only",
            "published_membership_changed":False,"frequency_or_models_changed":False,"production_release_allowed":False}
    out=[old[k] for k in sorted(old)]
    rest=sorted(set(scope)-set(old))
    receipt={"owner_boundary_decisions":len(out),"remaining_exact_readings":rest,
             "accepted":sum(x["accept_current_boundary"] for x in out),
             "excluded":sum(not x["accept_current_boundary"] for x in out),
             "reply_provenance_sha256":data["reply_provenance_sha256"],"production_release_allowed":False,
             "uncompressed_sha256":dump(result_file,out)}
    result_receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","verified-response"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.verified_response)

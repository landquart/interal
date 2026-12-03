"""Bind independently reviewed editorial histories to locked development triage.
The new source captures are editorial excerpts, not a reconstruction of frozen HTML.
Do not promote membership or allocate lexical frequency from this packet.
"""
import json
from pathlib import Path
from collections import defaultdict
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import dump

LABEL="stage643-independent-editorial-formation-delta-20261203"
TRIAGE="stage643-editorial-baseline-source-triage-20261203"
ACTIVE={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}

def load_packet(work):
    p=json.loads((work/(LABEL+".json")).read_text())
    tr=json.loads((work/(TRIAGE+"-receipt.json")).read_text())
    if p["triage_sha256"]!=tr["output_sha256"] or tr["protected_validation_labels_accessed"] or not tr["scope_ids_reviewed_only_in_development"]:
        raise ValueError("editorial review must match pinned developmental triage")
    groups=locked(work,TRIAGE+".jsonl.gz",TRIAGE+"-receipt.json","output_sha256")
    by_scope={r["scope"]:(g,r) for g in groups if not g["contains_uninspected_non_development_scope"] for r in g["pending_development_readings"]}
    sources=p["sources"];seen=set();out=[]
    for q in p["records"]:
        i=q["archive_id"]
        if i in seen or i not in by_scope:raise ValueError("duplicate or non-development scope")
        seen.add(i);g,r=by_scope[i]
        if (q["family"],q["language"],q["word"],q["POS"])!=(g["family"],g["language"],r["word"],r["archival_POS"]):
            raise ValueError("editorial recipient scope mismatch")
        if q["production_changed"] or not q["no_membership_or_frequency_transferred"] or not q["archive_gloss"] or not q["first_component"]:
            raise ValueError("not a formation-only packet")
        if not q["stable_model"].startswith("stage643:model:"+q["family"].split(":")[-1]+":"+q["language"]+":"):
            raise ValueError("wrong model namespace")
        if q["external_gloss_bridge"]:
            if r["exact_literal_slots"] or len(r["native_article_pointers"])!=1 or not r["native_article_pointers"][0][1]:
                raise ValueError("editorial bridge is no longer the exact pending head")
            native=["editorially_reviewed_gloss_bridge",r["native_article_pointers"],q["archive_gloss"]]
        else:
            if len(r["exact_literal_slots"])!=1:raise ValueError("unique exact recipient required")
            native=["locked_native_slot",r["exact_literal_slots"][0]]
        refs=[sources[x] for x in q["source_keys"]]
        if not refs or any(not x["url"].startswith("https://") or not x["excerpt"] or not x["locator"] for x in refs):
            raise ValueError("missing editorial documentary locator")
        out.append({**q,"old_model":g["archival_group"],"reference":[native,*refs],
                    "decision_reason":" ".join(x["analysis"] for x in refs)})
    target=defaultdict(set)
    for r in out:target[r["old_model"]].add(r["archive_id"])
    full=sorted(g["archival_group"] for g in groups if g["archival_group"] in target and target[g["archival_group"]]=={x["scope"] for x in g["pending_development_readings"]})
    return out,dict(exact_editorial_formations=len(out),fully_documented_pending_archive_groups=len(full),group_ids=full,
                    source_entries=len(sources),reused_source_references=sum(len(r["source_keys"]) for r in out)-len(sources),
                    membership_changes=0,frequency_transfers=0,final_representatives=0,production_changed=False,
                    original_source_bytes_replayed=False,full_assembly_completed=False)

def bind_into_assembly(work,archive,development_slots,confirmed,prior_work,owner,forms):
    rows,receipt=load_packet(work)
    for q in rows:
        i=q["archive_id"];a=archive[i]
        exact=tuple(q[k] for k in ("family","language","word","lexeme","sense"))
        if i not in development_slots or i in owner or a["role"]=="base" or a["old_model"]!=q["old_model"] or a["gloss"]!=q["archive_gloss"] or tuple(a[k] for k in ("family","language","word","lexeme","sense"))!=exact:
            raise ValueError("editorial delta identity changed")
        if exact not in confirmed and exact not in prior_work and a["old_status"]!="owner_scope_retained":
            raise ValueError("no previously confirmed exact membership")
        if any(x["stable_model"]!=q["stable_model"] or x["component"]!=q["first_component"] for x in forms[i]):
            raise ValueError("conflicting previous model evidence")
        forms[i].append(dict(lane=LABEL,component=q["first_component"],stable_model=q["stable_model"],
                             source=q["reference"],explanation=q["decision_reason"]))
    return receipt

if __name__=="__main__":
    w=Path(__file__).parent
    rows,receipt=load_packet(w)
    receipt["output_sha256"]=dump(w/(LABEL+".preview.jsonl.gz"),rows)
    print(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2))

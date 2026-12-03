"""Explain scope gaps without moving reserved comparison rows into development."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import unicodedata as U,json
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,sql,dump
from verify_english_gcide_first_models import load

def norm(x):return U.normalize("NFC",str(x or "").strip())
def run(w,base,member):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("original evidence overlay changed")
    g={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    r=[];c=Counter();partition_shapes=Counter()
    with sql(base) as main,sql(member) as supplement:
        cross={f"et11:membership:{i}" for i, in supplement.execute("SELECT archive_id FROM development_archive_crosswalk WHERE linkage in ('exact_archival_scope','exact_archival_scope_with_editorial_note')")}
        all_f={f"et11:membership:{i}":(p,s,json.loads(q)) for i,p,s,q in supplement.execute("SELECT id,pos,archive_status,document_json FROM archive_evidence")}
        for i,l,f,word,s,x,split,state,raw in main.execute("SELECT id,language,family,word,sense_id,lexeme_id,split,status,payload FROM archival_diagnostic"):
            if i not in g:raise ValueError("archival scope was lost")
            z=g[i];p=json.loads(raw)
            if z["authority"]!="no_working_admissibility_claim":continue
            p0,s0,h=all_f.get(i,(None,None,{}))
            type_a=h.get("audit_identity");type_s=h.get("audit_exact_gloss")
            sound=type_a=="matching_headword_and_pos" and type_s=="exact_and_cited" and s0=="confirmed"
            if s0 is None:cls="no_earlier_current_author_proof_record"
            elif not sound:cls="older_record_present_but_not_identity_and_gloss_confirmed"
            elif i in cross:cls="other_exact_active_scope_gate_held"
            elif split=="internal_validation":cls="earlier_exact_archive_evidence_reserved_from_development"
            elif split=="archive_quarantine":cls="earlier_exact_archive_evidence_without_active_role_or_current_family"
            else:cls="earlier_exact_archive_evidence_needs_current_development_scope_join"
            c[cls]+=1;partition_shapes[split,cls]+=1
            if cls=="earlier_exact_archive_evidence_reserved_from_development" and state=="derivative_working_only":
                if (z["language"],z["word"],z["family"],z["lexeme"],z["sense"])!=(l,word,f,x,s):
                    raise ValueError("comparison-only scope identity drift")
                r.append(dict(scope=i,language=l,family=f,current_lexeme=x,current_sense=s,snapshot_word=word,split=split,
                    existing_earlier_documentary_receipt_only=sound,active_development_authorization_exists=False,
                    existing_historical_membership_not_reopened_or_rejected=True,
                    old_formative_or_frequency_labels_deliberately_not_read_into_development=True))
    p=dict(current_no_working_admissibility_claim_scopes=sum(c.values()),
        exact_older_held_validation_derivative_scopes=len(r),scope_status_counts=dict(c),
        split_accounting=[[s,k,n] for (s,k),n in sorted(partition_shapes.items())],
        reserved_lexical_types_not_changed=True,scientific_independent_test_accessed=False,
        evaluation_partition_not_used_to_train_or_assign_models=True,production_changed=False,
        output_sha256=dump(w/"stage643-validation-partition-protection-witnesses.jsonl.gz",r))
    (w/"stage643-validation-partition-protection-witnesses-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","member"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member)

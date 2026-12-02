"""Audit exact model keys, conflicts, earlier documentary assignments and pool blockers."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import sql,dump

def run(work,base,membership):
    raw=gzip.decompress((work/"archival-model-scopes-4362.jsonl.gz").read_bytes())
    pin=json.loads((work/"scope-intake-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["scope_sha256"]:raise ValueError("pool corpus differs from intake")
    groups=list(map(json.loads,raw.splitlines()))
    by_lexeme=defaultdict(set); by_source=defaultdict(set); by_id={}; by_word=defaultdict(set)
    for g in groups:
        k=g["family"],g["language"];mid=g["model_id"];by_source[*k,g["source_model"]].add(mid)
        for x in g["archive_scope_rows"]:
            by_lexeme[*k,x["lexeme"]].add(mid);by_word[*k,x["word"]].add(x["lexeme"])
            if x["id"] in by_id:raise ValueError("archival membership already indexed in another group")
            by_id[x["id"]]=mid
    findings=[];c=Counter()
    with sql(base) as db,sql(membership) as evidence:
        for i,doc,l,w,p,f,x,s,link in evidence.execute("""SELECT a.id,a.document_json,a.language,a.word,a.pos,
              x.family,x.lexeme,x.sense,x.linkage FROM archive_evidence a LEFT JOIN development_archive_crosswalk x ON
              a.id=x.archive_id WHERE json_extract(a.document_json,'$.target_model_status') IN ('assigned','hold')
              ORDER BY cast(a.id as integer)"""):
            a=json.loads(doc);rev=a["target_model_status"]
            if not a["target_model_reason"] or not a["target_sources"]:
                outcome="archival_note_without_documented_first_component"
            elif rev=="hold":
                outcome="earlier_explicit_model_hold_preserved"
            elif not all((f,x,s)) or link not in ("exact_archival_scope","exact_archival_scope_with_editorial_note"):
                outcome="documentary_formation_present_but_live_membership_unbound"
            else:
                outcome="documentary_formation_bound_to_exact_archival_scope"
            c[outcome]+=1
            findings.append({"archive_id":i,"earlier_source_status":rev,"language":l,"word":w,"pos":p,"family":f,
                "lexeme_id":x,"sense_id":s,"old_pool_id":by_id.get("et11:membership:"+i),
                "previous_source_model":a["archived_model"],"documentary_first_formation":a["target_model"],
                "reason":a["target_model_reason"],"sources":a["target_sources"],"result":outcome,
                "selected_representative":None})
        historical=[]
        for i,f,l,s,m,p in db.execute("SELECT id,family,language,status,model_key,payload FROM owner_model_proposal ORDER BY id"):
            a=json.loads(p)
            if s=="documentary_proposal":
                historical.append({"id":i,"family":f,"language":l,"word":a["word"],"prior_stable_model_key":m,
                                   "documentary_reason":a["reason"],"prior_scope":a["source_reading"],"scope_binding":a["membership_id"],
                                   "preserved_verbatim_status":s,"pool_closed":a["pool_closed"],"selected_representative":None})
    unresolved=[]
    for g in groups:
        i,f,l=g["model_id"],g["family"],g["language"];e=g["archive_scope_rows"];keys=(f,l)
        issues=[]
        if not e:issues.append("no_active_archival_scope")
        if any(len(by_lexeme[*keys,x["lexeme"]])>1 for x in e):issues.append("lexeme_in_multiple_model_ids_needs_scope_review")
        if any(len(by_word[*keys,x["word"]])>1 for x in e):issues.append("same_spelling_distinct_ids_no_automatic_merge")
        if len(by_source[*keys,g["source_model"]])>1:issues.append("same_archived_label_distinct_model_ids")
        if any(x["id"]==g["prior_representative"] for x in e) is False and g["prior_representative"]:issues.append("former_representative_not_in_active_archived_pool")
        if not any(x["frequency_reading_attested"] for x in e) and e:issues.append("no_exact_lexeme_frequency_in_archived_profiles")
        if not g["documentary_model_validated_by_census"]:issues.append("archival_label_not_documentary_component_assignment")
        unresolved.append({"model_id":i,"family":f,"language":l,"candidate_count":len(e),"checks":issues,
           "model_complete":False,"selected_representative":None,"production_changed":False})
    report={"pools":len(unresolved),"exact_archival_scopes_recovered":c["documentary_formation_bound_to_exact_archival_scope"],
         "earlier_explicit_notes":dict(c),"documentary_owner_proposals":len(historical),
         "pooled_issue_counts":dict(Counter(k for x in unresolved for k in x["checks"])),
         "archive_formations_sha256":dump(work/"archival-formations-and-holds.jsonl.gz",findings),
         "owner_model_proposals_sha256":dump(work/"preserved-owner-documentary-model-proposals.jsonl.gz",historical),
         "archival_model_issues_sha256":dump(work/"archival-model-pool-issues.jsonl.gz",unresolved),
         "production_changed":False}
    (work/"archive-model-boundary-receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","membership"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.membership)

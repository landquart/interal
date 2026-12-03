"""Recover traceable family routing for development-only records with earlier cited evidence."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load

def run(w,base,member):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("immutable project archive changed")
    today={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    out=[]; reasons=Counter();aliases=defaultdict(set)
    with sql(base) as main,sql(member) as overlay:
        for i,f,p in main.execute("SELECT id,form,payload FROM query_metadata"):
            if not i.startswith("et11:element:"):continue
            a=json.loads(p)
            if not isinstance(a,dict):continue
            for s in (f,*a.get("previous_labels",())):
                if s and isinstance(s,str):
                    aliases[s].add(i.replace(":element:",":family:"))
        raw_pos={}
        for i,p,s,b in overlay.execute("SELECT id,pos,archive_status,document_json FROM archive_evidence WHERE archive_status='confirmed'"):
            z=json.loads(b)
            if (z.get("audit_identity"),z.get("audit_exact_gloss"))==("matching_headword_and_pos","exact_and_cited"):
                raw_pos["et11:membership:"+i]=(p,z)
        known={i for i, in overlay.execute("SELECT id FROM owner_boundary_resolution")}
        for i,role,blob in main.execute("SELECT id,status,payload FROM archival_diagnostic WHERE split='development' AND status='role_unresolved'"):
            if i in known or i not in raw_pos:continue
            now=today[i];a=json.loads(blob);pos0,old=raw_pos[i]
            if now["authority"]!="no_working_admissibility_claim":continue
            oldf=old["family"]; word=now["word"]
            if now["family"] or a.get("family_label_id")!="et11:archive-family:"+oldf or now["language"]!=old["language"]:
                raise ValueError("old family label linkage is not the exact prior scope")
            hinted=sorted(aliases[oldf]);route="exact_earlier_label_unique_current_target" if len(hinted)==1 else "unresolved_multiple_family_aliases"
            reasons[route]+=1
            out.append(dict(stable_archive_scope=i,language=now["language"],word=word,exact_old_definition=now["gloss"],archive_wordclass=pos0,
                exact_older_family_label=oldf,previously_claimed_lexical_role=old.get("archived_role"),
                current_possible_family_ids=hinted,alias_route_state=route,cited_earlier_article_locators=old["matching_gloss_refs"],
                route_alias_is_not_lexical_admissibility=True,family_membership_assigned=False,root_representation_assigned=False,
                production_changed=False))
    p=dict(scoped_development_old_label_routes=len(out),stages=dict(reasons),
           frozen_internal_validation_or_quarantine_rows_never_used=True,
           earlier_confirmed_evidence_not_rejected_or_relabelled=True,
           output_sha256=dump(w/"stage643-development-family-alias-candidate-routes.jsonl.gz",out),production_changed=False)
    (w/"stage643-development-family-alias-candidate-routes-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","base","member"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member)

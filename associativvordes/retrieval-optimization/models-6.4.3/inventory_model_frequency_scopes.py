"""Freeze the 6.4.3 census without granting a model assignment or frequency."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import file_digest,sha256
import gzip
import json
import math
from pathlib import Path
import sqlite3

BASE_LOCK="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
MEMBER_LOCK="5bcc6d936a5df2be9191e8d37569d32d10b9fd9ca25b04d43e4ecf31ea8c58a5"
LANGS={"de","en","es","fr","it","ru"}

def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)

def sql(p):
    return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def digest(p):
    with p.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def dump(path,rows):
    raw="".join(canonical(r)+"\n" for r in rows).encode()
    path.write_bytes(gzip.compress(raw,mtime=0));return sha256(raw).hexdigest()

def interval(x):
    if len(x)!=2 or not all(isinstance(a,(int,float)) and math.isfinite(a) for a in x) or not 0<=x[0]<=x[1]<=100:
        raise ValueError("invalid F profile")
    return x

def rank_bounds(lexemes):
    if not lexemes:return [],None
    m=max(lo for lo,hi in lexemes.values())
    options=sorted(key for key,(lo,hi) in lexemes.items() if hi>=m)
    return options,options[0] if len(options)==1 else None

def run(base,membership,out):
    if (digest(base),digest(membership))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("input lock failed")
    out.mkdir(parents=True,exist_ok=True)
    with sql(base) as db,sql(membership) as ov:
        archived={i:(f,l,w,a,s,r,m,split,status,json.loads(p)) for i,f,l,w,a,s,r,m,split,status,p in db.execute(
            "SELECT id,family,language,word,lexeme_id,sense_id,role,model_id,split,status,payload FROM archival_diagnostic")}
        prof={(l,w):json.loads(doc) for l,w,doc in db.execute("SELECT language,word,payload FROM spelling_frequency WHERE mode='exact'")}
        latest={}
        for i,f,l,w,a,s,v,reason in ov.execute("""SELECT a.id,a.target_family,a.language,a.word,a.lexeme,a.sense,b.verdict,b.reason_code
              FROM owner_boundary_resolution b JOIN archived_boundary_evidence a ON a.id=b.id"""):
            past=archived.get(i)
            if not past or past[1:5]!=(l,w,a,s) or (past[0] is not None and past[0]!=f):
                raise ValueError("working owner scope does not match the frozen archival identity")
            latest[i]={"verdict":v,"reason":reason,"working_target_family":f}
        if len(latest)!=6 or sum(v["verdict"].startswith("owner_accepted") for v in latest.values())!=1:raise ValueError("missing accepted 6.4.2 owner review")
        pools=[];audit=Counter();sourceIssue=Counter();familyIssue=Counter();trusted_slots=set()
        for i,f,l,s,doc in db.execute("SELECT id,family,language,status,payload FROM archival_model_audit ORDER BY id"):
            r=json.loads(doc);rows=[]
            if r["pool_closed"] or r["selected_membership"]:raise ValueError("an archive model was silently approved")
            active=r["active_archive_ids"]
            if len(set(active))!=len(active):raise ValueError("duplicate case in named pool")
            for m in active:
                af,al,w,lex,sense,role,am,split,status,p=archived[m]
                if (af,al,am)!=(f,l,i) or role=="base":raise ValueError("archive pool mismatch")
                profile=prof.get((l,w));freq=interval(profile["F"]) if profile else [0,100]
                decision=latest.get(m);admissibility="prior_archival_only"
                if decision:
                    admissibility="latest_owner_exact"
                if profile:
                    for r0 in profile["observations"]:
                        hits=r0["hits"]
                        exact=[z for z in hits if z["match"]=="exact"]
                        match=("exact_spelling_has_no_certified_lexeme_ipm" if exact else "other_case_or_diacritic_hypothesis" if hits else
                               "full_absence" if r0["coverage"]=="full" else "truncated_absence" if r0["coverage"]=="truncated" else "coverage_unknown")
                        sourceIssue[l,match]+=1
                rows.append({"id":m,"lexeme":lex,"sense":sense,"role":role,"word":w,"input_partition":split,
                    "archive_state":status,"disposition":admissibility,"latest_owner":decision,
                    "spelling_F":freq,"frequency_reading_attested":bool(profile and profile["sense_IPM_certified"])})
                trusted_slots.add(m)
            n=len(rows);size="empty" if n==0 else "single" if n==1 else "multiple"
            audit[l,size]+=1
            if any(x["input_partition"] not in ("development","calibration") for x in rows):
                familyIssue[l,"contains_non_development_scope"]+=1
            freq_w,leader=rank_bounds({x["id"]:x["spelling_F"] for x in rows})
            pools.append({"model_id":i,"family":f,"language":l,"prior_status":s,"source_model":r["model"]["source_model_id"],
                "prior_representative":(r.get("old_representative") or {}).get("membership_id"),
                "archive_scope_rows":rows,"spelling_only_possible_leaders":freq_w,"spelling_only_strict_leader":leader,
                "selected_representative":None,"documentary_model_validated_by_census":False})
        orphan=[]
        for i,r in latest.items():
            if i in trusted_slots:continue
            f,l,w,lex,sense,role,mid,split,status,old=archived[i]
            orphan.append({"archive_id":i,"family":f,"language":l,"word":w,"lexeme":lex,"sense":sense,
                "prior_archived_role":role,"prior_model_id":mid,"owner_boundary":r,"existing_archival_model_pool_member":False})
        other={}
        for t in ("owner_model_proposal","prior_model_audit"):
            other[t]=dict(db.execute(f"SELECT status,count(*) FROM {t} GROUP BY status"))
        old_exact=db.execute("SELECT count(*) FROM effective_decision WHERE status='eligible' AND working_membership=1").fetchone()[0]
        overlay_absent=ov.execute("SELECT count(*) FROM extended_article_reading WHERE status='confirmed_documentary_current_correspondence'").fetchone()[0]
    cols={k:sum(n for (l,j),n in audit.items() if k==j) for k in ("empty","single","multiple")}
    if len(pools)!=4362 or set(l for l,k in audit)!=LANGS or len(prof)!=12230 or len(archived)!=13240:
        raise ValueError("baseline dimensions drifted")
    status={"pools":len(pools),"archive_candidate_scopes":len(trusted_slots),"archived_scope_rows":len(archived),
        "archived_pool_sizes":cols,"archived_pools_by_language":[[l,s,n] for (l,s),n in sorted(audit.items())],
        "source_observations_by_reason":[[l,s,n] for (l,s),n in sorted(sourceIssue.items())],
        "confirmed_working_seed_scopes":old_exact,"latest_exact_owner_choices":len(latest),"latest_owner_detached_from_pools":orphan,
        "earlier_proposal_registers":other,"spelling_frequency_profile_count":len(prof),
        "source_article_documentary_status_without_lexeme_grant":overlay_absent,
        "scope_sha256":dump(out/"archival-model-scopes-4362.jsonl.gz",pools),
        "production_changed":False,"final_representatives_assigned_by_stage_intake":0}
    (out/"scope-intake-receipt.json").write_text(json.dumps(status,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
    print({k:status[k] for k in ("pools","archived_pool_sizes","archived_scope_rows","confirmed_working_seed_scopes","latest_exact_owner_choices","spelling_frequency_profile_count","archive_candidate_scopes","scope_sha256")})

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("base","membership","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.base,a.membership,a.out)

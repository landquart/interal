"""Reconcile exact owner-routed archive opponents without editing membership or F."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from apply_bounds import J,need,sha,RANKS,logical_hash,documented

PARENT="afb0fed4802b33a78f2cbe402c1c8ff06000dee97d859595c39c2d2ba6fe277f"
LEDGER="stage643_exact_owner_routed_archive_roster_d175"
POOL="stage643_current_recorded_pool"
ALLOWED={
    "stage643_v41_exact_shared_primary_pivot_scopes":"reading",
    "stage643_v33_exact_national_native_scoped_population":"reading",
    "stage643_v21_indexed_national_morphology":"reading",
    "stage643_national_competitor_evidence":"sense",
}

def one(c,sql,args=()):
    r=c.execute(sql,args).fetchall()
    need(len(r)==1,f"not one exact row: {sql} {args}")
    return r[0]

def get(c, sql, args, pin=None):
    raw,=one(c,sql,args)
    need(not pin or hashlib.sha256(raw.encode()).hexdigest()==pin,"proof row SHA changed")
    return json.loads(raw)

def dossier(c,row,e):
    t,k=e["table"],e["key_field"]
    if t=="stage643_v154_national_competitor_census":
        need(k=="census_key","intersubjektiv census key")
        p=get(c,"SELECT payload FROM stage643_v154_national_competitor_census WHERE census_key=?",(e["key"],),e["sha256"])
        need(p["reference"]==e["record"][1] and p["whole_typed_model"]==row["child"] and
             p["source_articles"]==1 and len(p["slots"])==1 and not p["supplementary_slots"],"exact candidate census")
        slot=p["slots"][0]
        need(not slot["holds"] and not slot["alt_of"] and not slot["form_of"]
             and slot["status"]=="documented_formation_admission_separate"
             and slot["model"]==row["child"] and slot["source"][1:3]==[56924,0],"unreviewed German sense")
        proofs=slot["proofs"]
        need(len(proofs)==1 and proofs[0]["method"]=="prior_whole_formation_revalidated"
             and [(x["scope"],x["sense"],x["model"]) for x in proofs[0]["anchors"]]
                  ==[(row["anchor"],row["anchor_sense"],row["child"])],"German anchor boundary")
        return
    need(t in ALLOWED and k==ALLOWED[t],"unknown source")
    p=get(c,f"SELECT payload FROM {t} WHERE model=? AND reference=? AND {k}=?",
        (row["legacy"],e["record"][1],e["key"]),e["sha256"])
    need(not p.get("frequency_changed") and not p.get("admitted") and not p.get("membership_admitted"),"evidence scope")
    anchor,sense=row["anchor"],row["anchor_sense"]
    if t=="stage643_v41_exact_shared_primary_pivot_scopes":
        found=set()
        for lane in p["projection_refs"]:
            if lane["rank_table"] not in RANKS:continue
            if (lane["model"]==row["legacy"] and lane["exact_typed_reference"]==e["record"][1]
               and e["record"] in [v["source_rank_record"] for v in lane["pool_locks"]]
               and (anchor,sense) in {(u["scope"],u["sense"]) for u in lane["active_exact_first_formative_anchors"]}):
                found.add(lane["rank_table"])
        need(found==set(RANKS),"incomplete German original-source lane linkage")
    elif t=="stage643_v33_exact_national_native_scoped_population":
        need(p["current_pool_role"][1]==e["record"] and (anchor,sense) in
            {(u["scope"],u["sense"]) for u in p["live_exact_priors"]},"historical lexical linkage drift")
        need(p["typed_native_base"]=="retribution" and p["explicit_affix"]=="-al","native -al drift")
    else:
        need((p["base"]["id"],p["base"]["sense"])==(anchor,sense),"wrong exact parent")
        need(p["verified_queue_link"]["reference"]==e["record"][1] and p["verified_queue_link"]["F_upper"]==e["record"][-1]
             and {x["projection"] for x in p["exact_competitor_links"] if x["reference"]==e["record"][1]}=={"cond","less"},"English evidence not linked to both projections")
        need(p["national_edge"] in {"From retribution + -ary.","From retribution + -ist."},"new English route")

def run(base,parent,proof,out,receipt):
    need(not out.exists(),"output already exists")
    par=json.loads(parent.read_text())
    base_sha=sha(base)
    need(par["sha256_physical"]==base_sha and par["sha256_logical"]==PARENT,"parent build lock")
    proof_pin=sha(proof)
    need(proof_pin=="a8d46d19de30a3173c83e5c087e683888009357e400b46b4482ebe6a4753d4d8","proof packet SHA drift")
    rs=json.loads(proof.read_text())
    need(len({p["legacy"] for p in rs})==len(rs)==4,"approved roster size")
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        target=Path(tmp)/"index.sqlite"
        shutil.copyfile(base,target)
        c=sqlite3.connect(target.resolve().as_uri(),uri=True)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("ATTACH DATABASE ? AS orig",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
        need(logical_hash(c,{"ipm_lexeme_source","stage643_membership_ipm","ipm_lexeme","stage643_frequency_replay",
                            "binding",POOL,*RANKS,"stage643_ipm_bnc_single_native_upper"})==PARENT,"D174 logical baseline")
        c.execute(f"CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID")
        results=[]
        for a in sorted(rs,key=lambda q:q["legacy"]):
            old,new=a["legacy"],a["child"]
            v=a["revision"]
            owner=get(c,"SELECT payload FROM stage643_owner_postroot_batch_model_split_history WHERE legacy_model=? AND revision=?",(old,v),a["owner_sha256"])
            need(owner["authority"]=="user_direct_correction" and owner["legacy_model_survives"] and not owner["archived_original_competitors_require_scope_routing"],"owner split not accepted")
            need(owner["exact_scope_routing"].get(a["anchor"])==new and owner["exact_owner_rows"][a["anchor"]]["sense"]==a["anchor_sense"],"owner child scope")
            need(one(c,"SELECT m.sense_id,b.model_id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.id=?",(a["anchor"],))==(a["anchor_sense"],new),"live child scope")
            hit,=one(c,"SELECT m.id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.lexeme_id=? AND b.model_id=?",(a["winner"],old))
            need(owner["exact_scope_routing"].get(hit)==old,"winner no longer on legacy route")
            for item in a["exact_sources"]:
                dossier(c,a,item)
            records=[x["record"] for x in a["exact_sources"]]
            need(records and len({tuple(x) for x in records})==len(records),"archive accounting")
            for t in RANKS:
                past=get(c,"SELECT payload FROM stage643_original_cap_model_disposition WHERE rank_table=? AND model=?",(t,old),a["historical_hash"][t])
                need(past["recorded_competitors"]==records,"historical opponents not all accounted for")
                r=get(c,f"SELECT payload FROM {t} WHERE model=?",(old,))
                q=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,old))
                dest=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,new))
                need(r["new_or_changed_model_competitor_coverage_requires_recheck"]
                    and r["documented_representative"]==q["documented_representative"]==a["winner"]
                    and q["strict_recorded_representative"] is None
                    and q["status"]=="coverage_recheck_required"
                    and not q["recorded_competitors"]
                    and not any(r[k] for k in ("open_external_competitors","open_internal_competitors","open_prior_competitors")),"legacy rank drift")
                need(all(dest["recorded_competitors"].count(v)==1 for v in records),"child missing exact retained opponent")
                b,possible,win=documented({p["lexeme"]:p["F"] for p in r["documented_candidates"]})
                need(win==a["winner"] and b==r["frequency_bounds"] and possible==q["possible_documented_representatives"],"documented bounds changed")
                status="unique_in_documented_and_current_recorded_pool"
                r.update(current_recorded_pool_status=status,
                    strict_representative_within_documented_and_recorded_residual_pool=win,
                    new_or_changed_model_competitor_coverage_requires_recheck=False,
                    global_certified=False,coverage_complete=False)
                q.update(status=status,strict_recorded_representative=win,
                    representative_F_lower=b[0],unbounded_or_overlapping_recorded_competitors=[],
                    global_certified=False,coverage_complete=False)
                c.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(r),old))
                c.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(J(q),t,old))
                result=dict(rank_table=t,model=old,representative=win,F=b,child=new,
                    external_opponents_retained=records,owner_revision=v,proof_sha256=[x["sha256"] for x in a["exact_sources"]])
                results.append(result)
                c.execute(f"INSERT INTO {LEDGER} VALUES(?,?,?)",(t,old,J(result)))
        c.commit()
        need(one(c,"PRAGMA integrity_check")==("ok",) and not c.execute("PRAGMA foreign_key_check").fetchall(),"SQLite validation failure")
        audit={POOL:2*len(rs),**{t:len(rs) for t in RANKS}}
        for t, in c.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
            expect=audit.get(t,0)
            for x,y in (("main","orig"),("orig","main")):
                query=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}"'
                if expect:
                    need(one(c,f"SELECT count(*) FROM ({query})")==(expect,),f"unexpected changes: {t}")
                else:
                    need(c.execute(f"SELECT 1 FROM ({query}) LIMIT 1").fetchone() is None,f"unrelated change in {t}")
        totals={t:sum(json.loads(v).get("strict_representative_within_documented_and_recorded_residual_pool") is not None
                      for v, in c.execute(f"SELECT payload FROM {t}")) for t in RANKS}
        need(set(totals.values())=={1773+len(rs)},"strict census")
        logical=logical_hash(c,set(audit)|{LEDGER})
        c.close()
        os.replace(target,out)
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=proof_pin,new_models=len(rs),
        scoped_winner_totals=totals,models=results,global_certified=False,production_changed=False,complete=False,
        member_or_frequency_writes=0)
    need(sha(base)==base_sha and sha(proof)==proof_pin,"base/proof integrity")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("base","parent","proof","out","receipt"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    run(a.base,a.parent,a.proof,a.out,a.receipt)

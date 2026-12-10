"""One strict rank-only batch: exact retained and independently routed archive opponents."""
from argparse import ArgumentParser
from collections import Counter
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

PARENT="53a8fdf438505fa75283c4467d59c6c88376ba2018b32f375adfd3c3112883e0"
LEDGER="stage643_exact_owner_audited_archive_roster_d176"
POOL="stage643_current_recorded_pool"
D175="stage643_exact_owner_routed_archive_roster_d175"
HISTORY="stage643_owner_postroot_batch_model_split_history"

def one(c,sql,args=()):
    r=c.execute(sql,args).fetchall()
    need(len(r)==1,f"not one exact row: {sql} {args}")
    return r[0]

def get(c, sql, args, pin=None):
    raw,=one(c,sql,args)
    need(not pin or hashlib.sha256(raw.encode()).hexdigest()==pin,"proof row SHA changed")
    return json.loads(raw)

def asmultiset(rows):
    return Counter(map(tuple,rows))

def ordinary_doc(c, e, old, rank_table, live_map):
    child=e["child"]
    need(child!=old and child in live_map.values(),"not an owner-identified child")
    d=get(c,"SELECT payload FROM stage643_v181_reconciled_census WHERE id=?",(e["document"],),e["document_sha256"])
    need(d["reference"]==e["opponent"][1] and d["source_articles"]==1 and not d["supplementary_slots"] and
        (d.get("v181_whole_typed_model") or d.get("whole_typed_model"))==child,
        "external exact census not assigned to a single child")
    need(d["slots"] and all(z["model"]==child and z["status"]=="documented_formation_admission_separate"
         and not z["holds"] and not z["form_of"] and not z["alt_of"] and z["source"] and
         z["proofs"] and any(p["model"]==child for p in z["proofs"]) for z in d["slots"]),
         "open or different external exact scope")
    target=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(rank_table,child))
    need(target["recorded_competitors"].count(e["opponent"])==1,"lost or repeated routed opponent")

def compute(c,proof):
    output=[]
    for a in sorted(proof,key=lambda q:q["model"]):
        old=a["model"]
        locks={}
        live_map={}
        events=[]
        expected_revisions=[x["revision"] for x in a["events"]]
        need([v for v, in c.execute(f"SELECT revision FROM {HISTORY} WHERE legacy_model=? ORDER BY revision",(old,))]==expected_revisions,"hidden or missing owner revisions")
        preceding=None
        for e in a["events"]:
            p=get(c,f"SELECT payload FROM {HISTORY} WHERE legacy_model=? AND revision=?",(old,e["revision"]),e["sha256"])
            need(p["authority"]=="user_direct_correction" and p["legacy_model_survives"]
                and not p["archived_original_competitors_require_scope_routing"] and
                not p["comparator_arrays_copied_to_children"] and not p["suspended_scope_locks_kept_on_legacy"],"owner event not closed within documented scope")
            hist_set=p["original_admitted_binding_locks"]
            need(hist_set.keys()==p["exact_scope_routing"].keys() and (preceding is None or preceding==set(hist_set)),
                 "admitted predecessor not exhaustively routed")
            for t in RANKS:
                old_rank=json.loads(p["original_rank"][t][0])
                candidates=old_rank["documented_candidates"]
                lohi={}
                for v in hist_set.values():
                    k=v["lexeme"]
                    need(k not in lohi or lohi[k]==v["F"],"one lexeme has different archived scope bounds")
                    lohi[k]=v["F"]
                need(len(candidates)==len(lohi) and {x["lexeme"] for x in candidates}==set(lohi),
                     "documented predecessor candidate mismatch")
            for key, new in p["exact_scope_routing"].items():
                s=hist_set[key]
                if key in locks:
                    need(all(s[k]==locks[key][k] for k in ("lexeme","sense","word","scope")),"scope identity changes")
                locks[key]=s
                live_map[key]=new
            events.append(p)
            preceding={key for key, new in p["exact_scope_routing"].items() if new==old}
        need(live_map and preceding=={s for s,n in live_map.items() if n==old},"old scope chain")
        for key,new in live_map.items():
            lock=locks[key]
            need(one(c,"SELECT m.lexeme_id,m.sense_id,b.model_id,l.word FROM membership m JOIN binding b ON b.membership_id=m.id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?",(key,))
                 ==(lock["lexeme"],lock["sense"],new,lock["word"]),"current admitted exact identity")
        need({x for x, in c.execute("SELECT membership_id FROM binding WHERE model_id=?",(old,))}==preceding,
             "some admitted old candidates not covered")
        expected={locks[s]["lexeme"] for s in preceding}
        for t in RANKS:
            b=a["ranks"][t]
            archive=get(c,"SELECT payload FROM stage643_original_cap_model_disposition WHERE rank_table=? AND model=?",(t,old),b["archive_sha256"])
            past=archive["recorded_competitors"]
            need(past==b["opponents_before"] and
                all(json.loads(e["original_rank"][t][1])["recorded_competitors"]==past for e in events),
                "historical archived arrays not fully accounted")
            r=get(c,f"SELECT payload FROM {t} WHERE model=?",(old,))
            q=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,old))
            now=q["recorded_competitors"]
            need(now==b["retained"] and asmultiset(now+[x["opponent"] for x in b["moved"]])==asmultiset(past),"old and moved exact partition")
            need(r["new_or_changed_model_competitor_coverage_requires_recheck"]
                and q["strict_recorded_representative"] is None and q["status"]=="coverage_recheck_required"
                and not r["open_internal_competitors"] and not r["open_prior_competitors"]
                and len(r["documented_candidates"])==len(expected)
                and {x["lexeme"] for x in r["documented_candidates"]}==expected
                and all(x[0]=="external" for x in now)
                and sorted(map(tuple,r["open_external_competitors"]))==sorted((x[1],x[2]) for x in now),
                "unexpected mutable rank scope")
            for moved in b["moved"]:
                ordinary_doc(c,moved,old,t,live_map)
            bounds,poss,win=documented({p["lexeme"]:p["F"] for p in r["documented_candidates"]})
            need(win is not None and win==r["documented_representative"]==q["documented_representative"]
                 and bounds==r["frequency_bounds"] and poss==q["possible_documented_representatives"]
                 and q["representative_F_lower"]==bounds[0] and all(x[-1]<bounds[0] for x in now),"strict condition does not hold")
            status="unique_in_documented_and_current_recorded_pool"
            r.update(current_recorded_pool_status=status,
                strict_representative_within_documented_and_recorded_residual_pool=win,
                new_or_changed_model_competitor_coverage_requires_recheck=False,
                global_certified=False,coverage_complete=False)
            q.update(status=status,strict_recorded_representative=win,
                unbounded_or_overlapping_recorded_competitors=[],global_certified=False,coverage_complete=False)
            result=dict(rank_table=t,model=old,representative=win,F=bounds,
                        owner_revisions=expected_revisions,retained=len(now),
                        highest_retained_upper=max((v[-1] for v in now),default=None),moved=b["moved"])
            output.append((t,old,r,q,result))
    return output

def run(base,parent,proof,out,receipt):
    need(not out.exists(),"output already exists")
    par=json.loads(parent.read_text())
    base_sha=sha(base)
    need(par["physical_sha256"]==base_sha and par["logical_sha256"]==PARENT,"parent build lock")
    proof_pin=sha(proof)
    rs=json.loads(proof.read_text())
    need(rs and len({p["model"] for p in rs})==len(rs)
         and all(p["model"].split(":")[3] in {"en","de","ru"} for p in rs),"national proof scope")
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        target=Path(tmp)/"index.sqlite"
        shutil.copyfile(base,target)
        c=sqlite3.connect(target.resolve().as_uri(),uri=True)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("ATTACH DATABASE ? AS orig",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
        need(logical_hash(c,{POOL,*RANKS,D175})==PARENT,"D175 logical baseline")
        results=compute(c,rs)
        c.execute(f"CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID")
        for t,old,r,q,result in results:
            c.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(r),old))
            c.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(J(q),t,old))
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
        need(set(totals.values())=={1777+len(rs)},"strict census")
        logical=logical_hash(c,set(audit)|{LEDGER})
        c.close()
        os.replace(target,out)
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=proof_pin,new_models=len(rs),
        scoped_winner_totals=totals,models=[x[-1] for x in results],global_certified=False,production_changed=False,
        member_or_frequency_writes=0,complete=False)
    need(sha(base)==base_sha and sha(proof)==proof_pin,"base/proof integrity")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("base","parent","proof","out","receipt"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    run(a.base,a.parent,a.proof,a.out,a.receipt)

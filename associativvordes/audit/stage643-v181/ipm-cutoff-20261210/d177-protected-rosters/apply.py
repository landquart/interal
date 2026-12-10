"""Atomically apply the D177 scoped-rank replay; no lexical row is writable."""
import json
from pathlib import Path
import os
import shutil
import sqlite3
import sys
import tempfile
from replay import evaluate, get, one, need, RANKS, POOL
from apply_audited import J, sha, logical_hash

PARENT="a0d155e2b9f835c574dd6c38e7a4c4fc815c837c7becea3938179211aa923552"
D176="stage643_exact_owner_audited_archive_roster_d176"
LEDGER="stage643_exact_protected_archive_roster_d177"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
FLAG="new_or_changed_model_competitor_coverage_requires_recheck"
GOOD="unique_in_documented_and_current_recorded_pool"

def run(base,parent,proof,out,receipt):
    need(not out.exists() and not receipt.exists(),"unsafe output overwrite")
    par=json.loads(parent.read_text())
    sha_before=sha(base)
    need(par["physical_sha256"]==sha_before and par["logical_sha256"]==PARENT,"parent build lock")
    uri=base.resolve().as_uri()+"?mode=ro&immutable=1"
    with sqlite3.connect(uri,uri=True) as db:
        need(logical_hash(db,{POOL,*RANKS,D176})==PARENT,"parent logical lock")
        rows=evaluate(db)
    need(rows==json.loads(proof.read_text()) and len(rows)==4,"exact evidence must reproduce")
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        target=Path(tmp)/"candidate.sqlite"
        shutil.copyfile(base,target)
        with sqlite3.connect(target.resolve().as_uri(),uri=True) as c:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("ATTACH DATABASE ? AS orig",(uri,))
            c.execute(f"CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL, PRIMARY KEY(rank_table,model)) WITHOUT ROWID")
            for z in rows:
                t,m,w=z["rank_table"],z["model"],z["winner"]
                r=get(c,f"SELECT payload FROM {t} WHERE model=?",(m,))
                q=get(c,f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m))
                need(r[FLAG] and r[STRICT] is None and q["status"]=="coverage_recheck_required"
                     and q["strict_recorded_representative"] is None,"rank state changed previously")
                need(not q["unbounded_or_overlapping_recorded_competitors"],"unresolved current roster")
                r.update({FLAG:False,STRICT:w,"current_recorded_pool_status":GOOD,"global_certified":False,"coverage_complete":False})
                q.update(status=GOOD,strict_recorded_representative=w,global_certified=False,coverage_complete=False)
                c.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(r),m))
                c.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(J(q),t,m))
                c.execute(f"INSERT INTO {LEDGER} VALUES(?,?,?)",(t,m,J(z)))
            c.commit()
            need(one(c,"PRAGMA integrity_check")==("ok",) and not c.execute("PRAGMA foreign_key_check").fetchall(),"database integrity")
            changed={POOL:4,**{t:2 for t in RANKS}}
            for t, in c.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
                for x,y in (("main","orig"),("orig","main")):
                    diff=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}"'
                    n=changed.get(t,0)
                    if n:
                        need(one(c,f"SELECT count(*) FROM ({diff})")== (n,),"unexpected diff size in "+t)
                    else:
                        need(c.execute(f"SELECT 1 FROM ({diff}) LIMIT 1").fetchone() is None,"unexpected changes in "+t)
            counts={t:sum(json.loads(v).get(STRICT) is not None for v, in c.execute(f"SELECT payload FROM {t}")) for t in RANKS}
            need(all(counts[t]==par["scoped_winner_totals"][t]+2 for t in RANKS),"winner census")
            logical=logical_hash(c,{*changed,LEDGER})
        os.replace(target,out)
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),models=rows,
                new_models=2,scoped_winner_totals=counts,complete=False,global_certified=False,production_changed=False,
                member_or_frequency_writes=0)
    need(sha(base)==sha_before,"parent changed")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))

"""Atomically certify only exact recorded-roster comparisons proved by compile.py."""
import json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"d181-empty-predecessors"))
from compile import compile,ro,POOL,RANKS,FLAG,STRICT,GOOD,need
from apply_bounds import J,sha,logical_hash

PARENT="5229b6ff9edfe2e6e13d3a8d3cf0080f278d7d2c1132a4eed06301fd6ce87b69"
LEGACY={POOL,*RANKS,"stage643_exact_routed_predecessor_child_roster_d183"}
LEDGER="stage643_exact_retained_predecessor_child_roster_d185"

def run(base,parent,proof,out,receipt):
    need(not out.exists() and not receipt.exists(),"unsafe output overwrite")
    par=json.loads(parent.read_text())
    base_sha=sha(base)
    need(par["physical_sha256"]==base_sha and par["logical_sha256"]==PARENT,"parent build receipt changed")
    with ro(base) as db:
        need(logical_hash(db,LEGACY)==PARENT,"parent logical lock")
        audit=compile(db,only_retained=True)
    need(audit==json.loads(proof.read_text()),"exact proof must reproduce")
    rows=audit["models"]
    expected=len(rows)
    need(expected>0 and len({d["model"] for d in rows})==expected,"invalid proof roster")
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        target=Path(tmp)/"candidate.sqlite"
        shutil.copyfile(base,target)
        with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("ATTACH DATABASE ? AS orig",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
            db.execute(f"CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID")
            for z in rows:
                m=z["model"]
                for t,r in sorted(z["ranks"].items()):
                    w=r["winner"]
                    rank=json.loads(db.execute(f"SELECT payload FROM {t} WHERE model=?",(m,)).fetchone()[0])
                    pool=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m)).fetchone()[0])
                    kept=[x["retained"] for x in z["recorded_opponent_routes"][t] if x["typed_model"]==m]
                    need(rank[FLAG] and rank[STRICT] is None and pool["strict_recorded_representative"] is None
                         and sorted(map(tuple,pool["recorded_competitors"]))==sorted(map(tuple,kept))
                         and all(x[-1]<r["F"][0] for x in kept),"rank/pool drift")
                    rank.update({FLAG:False,STRICT:w,"current_recorded_pool_status":GOOD})
                    pool.update(status=GOOD,strict_recorded_representative=w)
                    need(not rank["coverage_complete"] and not rank["global_certified"]
                         and not pool["coverage_complete"] and not pool["global_certified"],"scope overstatement")
                    db.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(rank),m))
                    db.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(J(pool),t,m))
                    db.execute(f"INSERT INTO {LEDGER} VALUES(?,?,?)",(t,m,J({**z,"ranks":{t:r}})))
            db.commit()
            need(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
                 and not db.execute("PRAGMA foreign_key_check").fetchall(),"database integrity error")
            changed={POOL:2*expected,**{t:expected for t in RANKS}}
            for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
                for x,y in (("main","orig"),("orig","main")):
                    diff=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}"'
                    k=changed.get(t)
                    if k:
                        need(db.execute(f"SELECT count(*) FROM ({diff})").fetchall()==[(k,)],"unexpected change count in "+t)
                    else:
                        need(db.execute(f"SELECT 1 FROM ({diff}) LIMIT 1").fetchone() is None,"unexpected change in "+t)
            counts={t:sum(json.loads(v).get(STRICT) is not None for v, in db.execute(f"SELECT payload FROM {t}")) for t in RANKS}
            need(all(counts[t]==par["scoped_winner_totals"][t]+expected for t in RANKS),"scope census mismatch")
            logical=logical_hash(db,{*changed,LEDGER})
        os.replace(target,out)
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),new_models=expected,
                scoped_winner_totals=counts,filter_counts=audit["filter_counts"],complete=False,global_certified=False,
                production_changed=False,member_or_frequency_writes=0)
    need(sha(base)==base_sha,"parent changed on disk")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))

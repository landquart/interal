"""Atomically certify only exact recorded-roster comparisons proved by compile.py."""
import json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
from compile import compile,ro,POOL,RANKS,FLAG,STRICT,GOOD,need
from apply_bounds import J,sha,logical_hash

PARENT="d54195372f5c9c9868f58a2ca14eaf183b1e22ce19d3ab5f1df805e58c352218"
LEGACY={POOL,*RANKS,"stage643_ipm_exact_national_wikiform_merge_d189","ipm_lexeme","ipm_lexeme_source",
        "binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model"}
LEDGER="stage643_exact_de_ven_native_envelope_d190"

def run(base,parent,proof,out,receipt):
    need(not out.exists() and not receipt.exists(),"unsafe output overwrite")
    par=json.loads(parent.read_text())
    base_sha=sha(base)
    need(par["output_sha256"]==base_sha and par["logical_delta_sha256"]==PARENT,"parent build receipt changed")
    with ro(base) as db:
        need(logical_hash(db,LEGACY)==PARENT,"parent logical lock")
        checked=json.loads(proof.read_text())
        audit=compile(db,checked["native_sources"])
    need(audit==json.loads(proof.read_text()),"exact proof must reproduce")
    rows=audit["models"]
    keys={(z["rank_table"],z["model"]) for z in rows}
    expected=len({z["model"] for z in rows})
    need(expected==1 and len(keys)==len(rows)==len(RANKS)*expected and
         keys=={(t,z["model"]) for t in RANKS for z in rows},"invalid dual projection roster")
    with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
        target=Path(tmp)/"candidate.sqlite"
        shutil.copyfile(base,target)
        with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("ATTACH DATABASE ? AS orig",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
            db.execute(f"CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID")
            for z in rows:
                t=z["rank_table"];m=z["model"];w=z["winner"]
                rank=json.loads(db.execute(f"SELECT payload FROM {t} WHERE model=?",(m,)).fetchone()[0])
                pool=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m)).fetchone()[0])
                need(rank[FLAG] and rank[STRICT] is None and pool["strict_recorded_representative"] is None
                     and pool["recorded_competitors"]==z["current_retained"] and all(e[-1]<z["F"][0] for e in z["current_retained"]),
                     "rank/pool drift")
                rank.update({FLAG:False,STRICT:w,"current_recorded_pool_status":GOOD})
                pool.update(status=GOOD,strict_recorded_representative=w)
                need(not rank["coverage_complete"] and not rank["global_certified"]
                     and not pool["coverage_complete"] and not pool["global_certified"],"scope overstatement")
                db.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(rank),m))
                db.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(J(pool),t,m))
                db.execute(f"INSERT INTO {LEDGER} VALUES(?,?,?)",(t,m,J(z)))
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
            need(all(counts[t]==par["rank_status"][t][GOOD]+expected for t in RANKS),"scope census mismatch")
            logical=logical_hash(db,{*changed,LEDGER})
        os.replace(target,out)
    result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),new_models=expected,
                scoped_winner_totals=counts,normative_source_unresolved=True,external_widest_F=audit["konvenieren_possible_F"][1],complete=False,global_certified=False,
                production_changed=False,member_or_frequency_writes=0)
    need(sha(base)==base_sha,"parent changed on disk")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))

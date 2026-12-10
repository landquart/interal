"""Publish only the two exact recorded-pool projections and their proof ledger."""
from pathlib import Path
import json,os,shutil,sqlite3,sys,tempfile
from base_compile import compile as compile_empty,ro,POOL,T as RANKS,FLAG,STRICT,LOCK,h,ck as need
GOOD="unique_in_documented_and_current_recorded_pool"
def get(db,q,params):return json.loads(db.execute(q,params).fetchone()[0])
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,logical_hash
PARENT='f904c24236971fbd106e679e6af4e10d53a790d7d9f258829b3c06679fb89997'
PARENT_TABLES={POOL,*RANKS,"binding","ipm_lexeme","ipm_lexeme_source","stage643_frequency_replay","stage643_membership_ipm","stage643_ru_subtitle_envelopes_d208"}
LEDGER='stage643_exact_ru_recorded_rosters_d209'
def run(base,parent,proof,out,receipt):
 need(not out.exists() and not receipt.exists(),'unsafe output overwrite')
 par=json.loads(parent.read_text()); oldsha=sha(base)
 need(par['physical_sha256']==oldsha and par['logical_sha256']==PARENT,'parent receipt mismatch')
 y=json.loads(proof.read_text())
 with ro(base) as db:
  need(logical_hash(db,PARENT_TABLES)==PARENT,'parent logical lock')
  raw=Path(__file__).with_name('scope-locks.json').read_text()
  need(h(raw)==LOCK and J(compile_empty(db,json.loads(raw)))==J(y),'owner empty-roster proof replay differs')
 lock={(z['rank_table'],z['model']) for z in y['models']}; models={z['model'] for z in y['models']}
 n=len(models)
 need(n==2 and not y["skipped"] and y["global_certified"] is False and lock=={(t,m) for t in RANKS for m in models} and len(lock)==len(y['models']),'projection split')
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'out.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('PRAGMA foreign_keys=ON')
   db.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT,model TEXT,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for p in y['models']:
    t,m,w=p['rank_table'],p['model'],p['winner']
    rank=get(db,f'SELECT payload FROM {t} WHERE model=?',(m,))
    pool=get(db,f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m))
    need(t in RANKS and m in models and rank[FLAG] and rank[STRICT] is None and pool['strict_recorded_representative'] is None
         and not pool['recorded_competitors'] and p['maximum_possible_F']<p['F'][0],'prior rival or failed dominance')
    rank.update({STRICT:w,'current_recorded_pool_status':GOOD})
    pool.update(status=GOOD,strict_recorded_representative=w,unbounded_or_overlapping_recorded_competitors=[])
    need(all(not a['coverage_complete'] and not a['global_certified'] for a in (rank,pool)),'scope overstatement')
    db.execute(f'UPDATE {t} SET payload=? WHERE model=?',(J(rank),m))
    db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(pool),t,m))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,m,J(p)))
   db.commit()
   need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not db.execute('PRAGMA foreign_key_check').fetchall(),'sqlite integrity check')
   changed={POOL:2*n,**{t:n for t in RANKS}}
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
    for x,y0 in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y0}."{t}"'
     if t in changed:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(changed[t],)],'unexpected edits '+t)
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
   totals={t:db.execute(f'SELECT count(*) FROM {t} WHERE json_extract(payload,?) IS NOT NULL',(f'$.{STRICT}',)).fetchone()[0] for t in RANKS}
   national={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(all(par['scoped_winner_totals'][t]+n==totals[t] for t in RANKS),'winner census mismatch')
   logical=logical_hash(db,{*changed,LEDGER})
  os.replace(v,out)
 need(sha(base)==oldsha,'parent changed on disk')
 result=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=sha(proof),new_models=n,
             scoped_winner_totals=totals,scoped_national_winner_totals=national,complete=False,global_certified=False,
             production_changed=False,member_or_frequency_writes=0)
 receipt.write_text(J(result)+'\n');print(J(result))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

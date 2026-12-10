"""Publish only the two exact recorded-pool projections and their proof ledger."""
from pathlib import Path
import json,os,shutil,sqlite3,sys,tempfile
from verify import compile_full,c
from apply_bounds import need
POOL,RANKS,FLAG,STRICT=c.POOL,c.RANKS,c.FLAG,c.STRICT
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,logical_hash
GOOD="unique_in_documented_and_current_recorded_pool"
def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def get(db,q,args):
 return json.loads(db.execute(q,args).fetchone()[0])
PARENT='84c658b040ccaa5f37a2a92ce342d13b37ebbd30a865abfeab2352f6d8def661'
PARENT_TABLES={POOL,*RANKS,'stage643_exact_owner_route_worst_case_d194'}
LEDGER='stage643_exact_de_recorded_with_native_d195'
def run(base,parent,proof,out,receipt):
 need(not out.exists() and not receipt.exists(),'unsafe output overwrite')
 par=json.loads(parent.read_text()); oldsha=sha(base)
 need(par['physical_sha256']==oldsha and par['logical_sha256']==PARENT,'parent receipt mismatch')
 y=json.loads(proof.read_text())
 with ro(base) as db:
  need(logical_hash(db,PARENT_TABLES)==PARENT,'parent logical lock')
  need(J(compile_full(db,y['native_source']))==J(y),'native proof replay differs')
 lock={(z['rank_table'],z['model']) for z in y['models']}; models={z['model'] for z in y['models']}
 n=len(models)
 need(n and lock=={(t,m) for t in RANKS for m in models} and len(lock)==len(y['models']),'projection split')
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
    need(t in RANKS and m in models and rank[FLAG]==(not p.get('covered_direct_recorded_pool',False)) and rank[STRICT] is None and pool['strict_recorded_representative'] is None
         and pool['recorded_competitors']==p['current_retained'] and p['maximum_possible_F']<p['F'][0],'prior rival or failed dominance')
    rank.update({FLAG:False,STRICT:w,'current_recorded_pool_status':GOOD})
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

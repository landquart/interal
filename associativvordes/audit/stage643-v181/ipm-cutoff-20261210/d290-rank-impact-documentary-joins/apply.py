"""Atomically apply development-only formation proof overlays. No admission or rank edits."""
import argparse,hashlib,json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='4088809d27180dce9e65e97262d06a902640c9d7be9aaf1d0d82fa8da141f32b'
NEW='stage643_v290_documentary_scope_rank_impact'
T0={'stage643_v289_national_formation_scope_overlay','stage643_v289_protected_history_supplement'}
RVIEW='stage643_v289_effective_scope_formation'
POOL='stage643_current_recorded_pool'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof)
 need(sha(a.base)==par['physical_sha256'] and par['logical_sha256']==PARENT and sha(a.proof)==load(a.lock)['sha256'],'exact parent/packet pins')
 rows=proof['records']
 need(len(rows)==102 and len({(j['census_id'],j['source_slot'],j['rank_table']) for j in rows})==102 and proof['existing_rank_unchanged'] and not proof['complete'] and not proof['global_certified'],'all 51 exact scope/projection pairs only')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on');db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'base logical state')
   db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_slot INT NOT NULL,rank_table TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_slot,rank_table),FOREIGN KEY(census_id) REFERENCES stage643_v181_reconciled_census(id)) WITHOUT ROWID')
   for j in rows:
    cid=j['census_id']; slot=j['source_slot']; rt=j['rank_table']; md=j['model']
    need(rt in RANKS and not any(j[k] for k in ('global_certified','membership_admitted','frequency_changed')),'only documentary ledger')
    pay,=db.execute(f'SELECT development_overlay FROM {RVIEW} WHERE census_id=? AND source_slot=?',(cid,slot)).fetchone()
    need(H(pay)==j['documentary_overlay_sha256'],'exact overlay scope')
    now,=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(rt,md)).fetchone()
    rr,=db.execute(f'SELECT payload FROM {rt} WHERE model=?',(md,)).fetchone()
    need(H(now)==j['recorded_pool_sha256'] and H(rr)==j['rank_sha256'],'exact archived rank input')
    if j['proof']:
     for table,where,args,hh in j['proof'].get('prior_locks',[]):
      raw,=db.execute(f'SELECT payload FROM {table} WHERE {where}',args).fetchone()
      need(H(raw)==hh,'exact previous proof lock')
    if j['disposition']=='strict_documented_whole_head_ceiling_below_scoped_floor':
     need(j['exact_source_bound_F']<j['existing_floor_F'] and j['existing_representative'],'strict recorded bound')
    db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?)',(cid,slot,rt,J(j)))
   db.commit();need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unrelated data drift '+t)
   logic=logical_hash(db,{NEW})
  out=a.out/'D290.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
   changed_tables={NEW:len(rows)},rank_changes=0,documentary_scope_rank_checks=len(rows),documentary_scope_rank_tally=proof['tally'],
   parent_logical_sha256=PARENT,proof_sha256=sha(a.proof),complete=False,global_certified=False,production_changed=False,
   membership_changes=0,source_interval_changes=0,integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','lock','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())

"""Apply only three strictly improved recorded SAN comparator caps from authenticated BNC."""
import argparse,hashlib,json,math,os,shutil,sqlite3,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from apply_bounds import J,need,logical_hash,RANKS,sha
PARENT='dcf4c22eef4bdbbe512c3b98739070ce2138d8f3645eea9409f442bf2008cfe2'
PROOF='e01fcdbf6199a9429fc7b035526464d4fff6098a377641b2bb62fcbb12113a7f'
POOL='stage643_current_recorded_pool'
LEDGER='stage643_en_sanitas_recorded_bnc_caps_d237'
MODEL='stage643:model:san:en:latin-pivot:sanitas'
OLD='coverage_recheck_required'
EDIT={'phytosanitary\tadj','sanitarian\tadj','sanitarian\tnoun'}
T0={'ipm_lexeme','binding','stage643_frequency_replay','model',POOL,*RANKS,'stage643_exact_ag_interaktion_roster_d236'}
def rank_counts(c):
 return {t:c.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
def run(a):
 par=json.loads(a.parent.read_text())
 need(sha(a.base)==par['physical_sha256'] and PARENT==par['logical_sha256'] and sha(a.proof)==PROOF,'parent and proof locks')
 x=json.loads(a.proof.read_text())
 need(x['model']==MODEL and not x['global_certified'] and not x['coverage_closed'] and x['DB_writes']==0,'SAN exact scope')
 a.out.mkdir(parents=True,exist_ok=False)
 with tempfile.TemporaryDirectory(dir=a.out) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on')
   db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,T0)==PARENT,'D236 exact logical state')
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for t in RANKS:
    z=x['rank_projections'][t]
    (p,),=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,MODEL))
    need(hashlib.sha256(p.encode()).hexdigest()==z['baseline_pool_sha256'],'predecessor comparator row')
    q=json.loads(p)
    floor=q['representative_F_lower']
    need(floor==x['F_floor'] and q['status']==z['status_unchanged']==OLD and not q['global_certified'] and not q['coverage_complete'] and q['strict_recorded_representative'] is None,'unresolved broader boundary')
    need(q['recorded_competitors']==q['unbounded_or_overlapping_recorded_competitors']==z['previous'],'unchanged recorded roster')
    new=z['proposed_comparators'];old=z['previous']
    need(len(new)==len(old)==6 and [e[:3] for e in new]==[e[:3] for e in old],'exact stable comparator identity')
    need(all(math.isfinite(b[-1]) and 0<=b[-1]<=a0[-1] for a0,b in zip(old,new)) and {b[1] for a0,b in zip(old,new) if b[-1]<a0[-1]}==EDIT,'exact strict caps')
    holds=[e for e in new if e[-1]>=floor]
    need(len(holds)==5 and {e[1] for e in new if e not in holds}=={'phytosanitary\tadj'},'only proved dissenting bound clears')
    q.update(recorded_competitors=new,unbounded_or_overlapping_recorded_competitors=holds)
    db.execute(f'UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?',(J(q),t,MODEL))
    db.execute(f'INSERT INTO {LEDGER} VALUES (?,?,?)',(t,MODEL,J(dict(proof_sha256=PROOF,rank_projection=z,F_floor=floor,global_certified=False,remaining_overlapping=holds))))
   db.commit()
   need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database validation')
   for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
    for u,w in [('main','orig'),('orig','main')]:
     d=f'SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {w}."{t}"'
     if t==POOL:need(db.execute(f'SELECT count(*) FROM ({d})').fetchone()==(2,),'only two corresponding projection rows')
     else:need(db.execute(f'SELECT 1 FROM ({d}) LIMIT 1').fetchone() is None,'unrelated table '+t)
   totals=rank_counts(db);need(totals==par['scoped_winner_totals'],'no representative changes')
   logic=logical_hash(db,{POOL,LEDGER})
  out=a.out/'D237.sqlite';os.replace(v,out)
 ans=dict(physical_sha256=sha(out),logical_sha256=logic,scoped_winner_totals=totals,scoped_national_winner_totals=par['scoped_national_winner_totals'],
   corrected_recorded_comparisons=3,changed_projection_rows=2,comparisons_proved_below_floor=1,
   remaining_overlapping_comparisons=5,representative_changes=0,model=MODEL,proof_sha256=PROOF,
   production_changed=False,global_certified=False,complete=False,membership_changes=0,source_interval_changes=0,
   integrity_check='ok',foreign_key_check='ok')
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(ans)+'\n')
 print(J(ans))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())

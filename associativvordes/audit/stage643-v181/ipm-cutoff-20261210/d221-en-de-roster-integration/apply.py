"""Combine independently recompiled exact-scope rank proofs with no membership writes."""
from pathlib import Path
import collections,json,os,shutil,sqlite3,sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,sha,logical_hash,RANKS,need
POOL='stage643_current_recorded_pool'
LEDGER='stage643_exact_en_de_routed_rosters_d221'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
PARENT='19a86016e9df89378d9f35df661acf1d6fae5ed31ba4e47850bac5910115e07e'
def fetch(c,t,wh,*args):
 r,=c.execute(f'select payload from {t} where {wh}',args).fetchall()
 return json.loads(r[0])
def run(base,parent,plan,out,receipt,*proofs):
 need(not out.exists() and not receipt.exists(),'do not overwrite existing outputs')
 old=sha(base);p=json.loads(parent.read_text())
 need(p['physical_sha256']==old and p['logical_sha256']==PARENT,'parent receipt lock')
 cfg=json.loads(plan.read_text())
 need(len(proofs)==len(cfg['proofs']) and [sha(k) for k in proofs]==cfg['proofs'],'recompiled proof digest lock')
 rs={}
 for k in proofs:
  q=json.loads(k.read_text())
  need(q['global_certified'] is False,'not a scoped certificate')
  for row in q['models']:
   key=(row['rank_table'],row['model'])
   need(key not in rs,'overlapping proof scope')
   rs[key]=row
 models=set(cfg['models'])
 need(set(rs)=={(t,m) for t in RANKS for m in models},'exact double projection')
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(base,v)
  with sqlite3.connect(v.resolve().as_uri(),uri=True) as db:
   db.execute('pragma foreign_keys=on')
   db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
   need(logical_hash(db,set(cfg['parent_tables']))==PARENT,'parent logical lock')
   db.execute(f'CREATE TABLE {LEDGER}(rank_table TEXT NOT NULL,model TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(rank_table,model)) WITHOUT ROWID')
   for (t,m),z in sorted(rs.items()):
    r=fetch(db,t,'model=?',m);q=fetch(db,POOL,'rank_table=? and model=?',t,m)
    w=z['winner']; lo,hi=r['frequency_bounds']; upper=z['maximum_possible_F']
    need(r['documented_representative']==q['documented_representative']==w and q['representative_F_lower']==lo
      and z['F'][0]==lo and r[FLAG] and r[STRICT] is None and q['strict_recorded_representative'] is None
      and r['current_recorded_pool_status']==q['status']=='coverage_recheck_required' and not q['recorded_competitors'],
      'current row drift or unresolved live comparator')
    need(upper is None or upper<lo,'archived rival not strictly bounded')
    need(all(not v['coverage_complete'] and not v['global_certified'] for v in (r,q)),'scope overstatement')
    r.update({STRICT:w,'current_recorded_pool_status':GOOD})
    q.update(status=GOOD,strict_recorded_representative=w,unbounded_or_overlapping_recorded_competitors=[])
    db.execute(f'update {t} set payload=? where model=?',(J(r),m))
    db.execute(f'update {POOL} set payload=? where rank_table=? and model=?',(J(q),t,m))
    db.execute(f'insert into {LEDGER} values(?,?,?)',(t,m,J(z)))
   db.commit()
   need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
   diffn={POOL:2*len(models),**{t:len(models) for t in RANKS}}
   for t, in db.execute("select name from orig.sqlite_master where type='table'"):
    for a,b in (('main','orig'),('orig','main')):
     diff=f'SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}"'
     if t in diffn:need(db.execute(f'SELECT count(*) FROM ({diff})').fetchall()==[(diffn[t],)],'unexpected edits '+t)
     else:need(db.execute(f'SELECT 1 FROM ({diff}) LIMIT 1').fetchone() is None,'unexpected changes '+t)
   totals={t:db.execute(f'SELECT count(*) FROM {t} WHERE json_extract(payload,?) IS NOT NULL',(f'$.{STRICT}',)).fetchone()[0] for t in RANKS}
   national={t:db.execute(f"SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.strict_recorded_representative') IS NOT NULL",(t,)).fetchone()[0] for t in RANKS}
   need(all(p['scoped_winner_totals'][t]+len(models)==totals[t] and p['scoped_national_winner_totals'][t]+len(models)==national[t] for t in RANKS),'winner census mismatch')
   logical=logical_hash(db,{*diffn,LEDGER})
  os.replace(v,out)
 need(sha(base)==old,'base changed')
 res=dict(logical_sha256=logical,physical_sha256=sha(out),proof_sha256=cfg['proofs'],new_models=len(models),
   scoped_winner_totals=totals,scoped_national_winner_totals=national,complete=False,global_certified=False,
   production_changed=False,member_or_frequency_writes=0)
 receipt.write_text(J(res)+'\n');print(J(res))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

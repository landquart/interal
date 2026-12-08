"""Restore one exact archived comparison without changing bounds or admission."""
import argparse, ast, itertools, json, pathlib, shutil, sqlite3
from apply_batch3 import H,J,sha,plan,req,ro
A='57d0a67353a72bf239ae7952e84a23efa783e8c382b0b0bacf5c7db1a816f66e'
T='stage643_conditional_exact_later_suffix_archived_comparison_20261208'
POOL='stage643_current_recorded_pool'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
RANK=['stage643_model_rank','stage643_working_rank']
REF='accompanier\tnoun'
OLD='stage643:model:pan:en:prefix:together:con'
DST='stage643:model:pan:en:latin-pivot:companio'
HISTORY='stage643_owner_postroot_batch_model_split_history'
ANCHOR='et11:membership:12984'
def load_refresh(path):
 tree=ast.parse(path.read_text())
 func=next(a for a in tree.body if isinstance(a,ast.FunctionDef) and a.name=='plan')
 sub=next(a for a in func.body if isinstance(a,ast.FunctionDef) and a.name=='refresh')
 out={}
 exec(compile(ast.Module(body=[sub],type_ignores=[]),str(path),'exec'),{'req':req,'KEY':KEY},out)
 return out['refresh']
def build(base,previous,refresh):
 req(sha(previous)==A,'earlier experimental checkpoint drift')
 pr,hs=plan(base,allow_archived_accompanier=True)
 exact=[(k,v) for k,v in pr.items() if v['reference']==REF]
 req(len(exact)==1,'unique approved source not present')
 rid,z=exact[0]
 req(z['model']==DST and z['parent']['membership']==ANCHOR and z['source_kind']=='primary','wrong destination or proof')
 req(z['live_pool_occurrences']==0 and z['archived_pool_occurrences']==1,'unexpected pool')
 expect={}
 with sqlite3.connect(ro(previous),uri=True)as c:
  ck=z['census_key'];x=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(ck,)).fetchone()[0])
  req(len(x['slots'])==1 and x['slots'][0]['source']==z['source'] and not x['supplementary_slots'] and not x['all_prior_source_roles'],'not one exact, eligible census reading')
  req(not c.execute('select 1 from stage643_conditional_exact_later_suffix_third_batch_20261208 where id=?',(rid,)).fetchone(),'scope already answered')
  old=[]
  for raw, in c.execute('select payload from '+HISTORY+' where legacy_model=?',(OLD,)):
   h=json.loads(raw)
   if h.get('lane')!='cond' or h['legacy_model_survives']:continue
   if h['archived_original_competitors_require_scope_routing'] and h['exact_scope_routing'].get(ANCHOR)==DST:
    old.append(h)
  req(len(old)==1,'archived record not unambiguously scoped')
  h=old[0]; records=[]
  for t in RANK:
   p=json.loads(h['original_rank'][t][1])
   req((p['language'],p['family'])==(z['language'],z['family']),'archive reading mismatch')
   x=[(i,r) for i,r in enumerate(p['recorded_competitors']) if r[:2]==['external',REF]]
   req(len(x)==1,'archived reference absent or duplicate')
   records.append(x[0][1])
  req(records[0]==records[1],'archived comparators not exact across mirrors')
  rec=records[0]
  req(not c.execute('select 1 from model where id=?',(OLD,)).fetchone(),'legacy model still live')
  change=[]
  for t in RANK:
   a=c.execute(f'select payload from {t} where model=?',(DST,)).fetchone()
   b=c.execute(f'select payload from {POOL} where rank_table=? and model=?',(t,DST)).fetchone()
   req(a and b,'missing destination')
   r,q=map(json.loads,(a[0],b[0]))
   req(not (r.get('coverage_complete') or r.get('global_certified') or q.get('global_certified')),'do not touch certified pool')
   req((q['language'],q['family'])==(z['language'],z['family']),'destination scope mismatch')
   req(not any(j[:2]==rec[:2]for j in q['recorded_competitors']),'destination duplicate')
   oldcert=q.get('strict_recorded_representative')
   q['recorded_competitors'].append(rec);r['open_external_competitors'].append(rec[1:3])
   refresh(r,q);expect[t,DST]=(J(r),J(q))
   change.append(dict(rank_table=t,model=DST,old_strict_recorded_representative=oldcert,new_strict_recorded_representative=q.get('strict_recorded_representative')))
   req(oldcert==q.get('strict_recorded_representative'),'unexpected strict leader shift')
 z=dict(z,rank_changed=True,ledger=dict(source_table=HISTORY,retired_source_model=OLD,destination_model=DST,original_archived_payload_sha256=H(h),exact_unchanged_frequency_record=rec,changes=change))
 return {rid:z},expect
def verify(previous,new,ev,ex):
 with sqlite3.connect(ro(new),uri=True)as c:
  c.execute('attach ? as anchor',(ro(previous),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,fresh=sc('anchor'),sc('main')
  req(set(fresh)-set(old)=={T} and all(fresh[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   order=','.join(str(i+1)for i in range(len(c.execute(f'pragma anchor.table_info("{t}")').fetchall())))
   query='select * from {}."'+t+'" order by '+order
   for a,b in itertools.zip_longest(c.execute(query.format('anchor')),c.execute(query.format('main'))):
    if a==b:continue
    req(a and b and t in [POOL,*RANK],'unexpected original table changed: '+t)
    if t==POOL:
     # Table key is rank_table/model; payload is final column.
     cols=[x[1] for x in c.execute(f'pragma anchor.table_info("{t}")')]
     rank,model=b[cols.index('rank_table')],b[cols.index('model')]
     want=ex[rank,model][1]
    else:
     cols=[x[1] for x in c.execute(f'pragma anchor.table_info("{t}")')]
     want=ex[t,b[cols.index('model')]][0]
    p=cols.index('payload')
    req(b[p]==want and a[:p]+a[p+1:]==b[:p]+b[p+1:],'unexpected rank record mutation')
   n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in ev.items()},'wrong new entries')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for arg in ('base','previous','v163-script'):p.add_argument('--'+arg,type=pathlib.Path,required=True)
 p.add_argument('--output',type=pathlib.Path);p.add_argument('--audit',type=pathlib.Path)
 a=p.parse_args();ev,ex=build(a.base,a.previous,load_refresh(a.v163_script))
 n=None
 if a.output:
  req(not a.output.exists(),'output exists');tmp=a.output.with_suffix('.tmp');req(not tmp.exists(),'stale temp')
  shutil.copyfile(a.previous,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in sorted(ev.items())])
    for (t,m),(r,q) in sorted(ex.items()):
     c.execute(f'update {t} set payload=? where model=?',(r,m))
     c.execute('update '+POOL+' set payload=? where rank_table=? and model=?',(q,t,m))
   tmp.replace(a.output)
  finally:tmp.unlink(missing_ok=True)
 if a.audit:n=verify(a.previous,a.audit,ev,ex)
 print(J(dict(baseline_sha256=A,proofs=ev,changed_rank_models=len({m for t,m in ex}),original_tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))

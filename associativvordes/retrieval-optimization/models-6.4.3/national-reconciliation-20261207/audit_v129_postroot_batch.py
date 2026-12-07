#!/usr/bin/env python3
"""Independent full SQLite diff and comparison lineage verification."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
LEG='stage643_owner_postroot_batch_model_split_history'
ROUTES='stage643_owner_postroot_batch_scope_route_history'
REV='stage643_owner_postroot_batch_revisions'
RANK=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def run(old,new,plan,lane):
 p=json.loads(plan.read_text())['lanes'][lane]; by={r['scope']:r for r in p}; scopes=set(by); former={r['old_model']for r in p}; children={r['new_model']for r in p}
 require(len(p)==len(by)==58 and all(r['language']in ('en','de','ru')for r in p),'current required sealed proposal count')
 u=lambda f:f.resolve().as_uri()+'?mode=ro&immutable=1'
 with sqlite3.connect(u(new),uri=True)as db:
  db.execute('attach ? as anchor',(u(old),))
  d=lambda sc:dict(db.execute('select name,sql from '+sc+'.sqlite_schema where name not like \'sqlite_%\''))
  a,b=d('anchor'),d('main')
  require(b.keys()==a.keys() and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
  def same(t,cl=None,ignore=()):
   f='select * from {}."'+t+'"'
   cond=' where "'+cl+'" not in ('+','.join('?'*len(ignore))+')'if cl else ''
   require(all(x==y for x,y in itertools.zip_longest(db.execute(f.format('anchor')+cond,ignore),db.execute(f.format('main')+cond,ignore))),
     'unrelated rows changed '+t)
  for t, in db.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   if t in {'membership','binding'}:same(t, 'id'if t=='membership'else 'membership_id',tuple(sorted(scopes)))
   elif t in {'model','stage643_current_recorded_pool',*RANK}:same(t,'id'if t=='model'else 'model',tuple(sorted(former|children)))
   elif t in (LEG,ROUTES,REV):same(t,'revision',(129,))
   else:same(t)
  rr={s:(m,d,json.loads(p0))for s,m,d,p0 in db.execute('select scope,legacy_model,child_model,payload from '+ROUTES+' where revision=129')}; require(set(rr)==scopes,'not all exact routes persisted')
  changes=collections.Counter()
  for s,x in sorted(by.items()):
   v0,=db.execute('select * from anchor.binding where membership_id=?',(s,))
   v1,=db.execute('select * from main.binding where membership_id=?',(s,))
   require(v0[1]==x['old_model']and v1[1]==x['new_model'] and v0[2:]==v1[2:] and (rr[s][0],rr[s][1])==(v0[1],v1[1]),
     'recorded binding frequency/provenance changed')
   a0,=db.execute('select * from anchor.membership where id=?',(s,));a1,=db.execute('select * from main.membership where id=?',(s,))
   h0=json.loads(a0[-1]);h1=json.loads(a1[-1]);require(a0[:-1]==a1[:-1] and rr[s][2]['original_membership_payload']==a0[-1],'protected identity evidence changed')
   require(all(h0[k]==h1[k] for k in h0 if k not in ('documented_model','first_postroot_formative')) and h1['documented_model']==x['new_model'],
     'old primary source evidence replaced')
   changes[x['language']]+=1
  lg={m:json.loads(p0)for m,p0 in db.execute('select legacy_model,payload from '+LEG+' where revision=129')}; require(set(lg)==former,'old projections missing')
  keep_count=closed=old_strict=0; carried=0
  for m,r in lg.items():
   survives=r['legacy_model_survives']; keep_count+=survives; closed+=not survives
   require(r['lane']==lane and r['no_historical_membership_or_frequency_mutation'] and not r['comparator_arrays_copied_to_children'],'mistaken outside transfer')
   for t in RANK:
    a0,=db.execute('select payload from anchor.'+t+' where model=?',(m,));old_strict+=bool(json.loads(a0[0])[KEY]) if t==RANK[0]else 0
    b0,=db.execute('select payload from anchor.stage643_current_recorded_pool where model=? and rank_table=?',(m,t))
    require(r['original_rank'][t]==[a0[0],b0[0]],'former rank not preserved verbatim')
    b1=db.execute('select payload from main.stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchall()
    require(bool(b1)==survives,'legacy status incorrectly propagated')
    if b1:
     q0=json.loads(b0[0]);q1=json.loads(b1[0][0])
     require(q0['recorded_competitors']==q1['recorded_competitors'],'old model lost exact competitor evidence')
    elif t==RANK[0]:carried+=len(json.loads(b0[0])['recorded_competitors'])
  for m in set(children)|{m for m,x in lg.items()if x['legacy_model_survives']}:
   ls=db.execute('select b.membership_id,m.lexeme_id,b.F_lower,b.F_upper from binding b join membership m on b.membership_id=m.id where b.model_id=? order by b.membership_id',(m,)).fetchall()
   expected={l:[a,b]for _,l,a,b in ls}
   for t in RANK:
    x,=db.execute('select payload from main.'+t+' where model=?',(m,));r0=json.loads(x[0])
    x,=db.execute('select payload from main.stage643_current_recorded_pool where model=? and rank_table=?',(m,t));q0=json.loads(x[0])
    require(expected=={z['lexeme']:z['F']for z in r0['documented_candidates']} and r0[KEY] is None and not q0['strict_recorded_representative'] and not q0['global_certified'] and not q0['coverage_complete'],'new scoped rank invalid')
    if m in children:require(not q0['recorded_competitors'],'outside cap copied to child')
  return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),reassignments=dict(changes),new_models=len(children),superseded_legacy=closed,
    legacy_survivors=keep_count,previous_strict_now_reopened=old_strict,unrouted_old_comparisons_exported=carried,otherwise_no_ipm_or_table_drift=True,no_new_certificates=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('old','new','packet'):p.add_argument(k,type=Path)
 p.add_argument('lane');a=p.parse_args();print(canon(run(a.old,a.new,a.packet,a.lane)))

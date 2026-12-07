#!/usr/bin/env python3
"""Independent all-table and field-level mutation audit for the bare EN SEQU recorded-pool guard."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v117_exact_prior_pursue_rank_scope import T,M,RANKS as TYPES,K,REP,BEFORE,AFTER,W
def run(old,new,lane):
 touched=set(TYPES)|{'stage643_current_recorded_pool'}
 with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True)as db:
  db.execute('attach ? as prev',(old.resolve().as_uri()+'?mode=ro',))
  names=lambda s:dict(db.execute(f"select name,sql from {s}.sqlite_schema where name not like 'sqlite_%'"))
  a,b=names('prev'),names('main');require(b.keys()-a.keys()=={T} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
  for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   q='"'+t+'"'
   cond=f' where model <> ?'if t in touched else ''
   args=(M,)if cond else ()
   require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q+cond,args),db.execute('select * from main.'+q+cond,args))),'altered old data beyond single exact model: '+t)
  for t in TYPES:
   p=f"select payload from {{}}.stage643_current_recorded_pool where model=? and rank_table=?"
   q=f"select payload from {{}}.{t} where model=?"
   p0,p1=[json.loads(db.execute(p.format(z),(M,t)).fetchone()[0])for z in ('prev','main')]
   r0,r1=[json.loads(db.execute(q.format(z),(M,)).fetchone()[0])for z in ('prev','main')]
   delta_p={'recorded_competitors','unbounded_or_overlapping_recorded_competitors'}
   delta_r={'open_external_competitors'}
   if lane=='cond':
    delta_p|={'strict_recorded_representative','status'};delta_r|={'current_recorded_pool_status',K}
   require(set(p0)==set(p1) and set(r0)==set(r1) and {k for k in p0 if p0[k]!=p1[k]}==delta_p and
      {k for k in r0 if r0[k]!=r1[k]}==delta_r and not (p1['global_certified']or p1['coverage_complete']),
      'rank changed outside the exact localized removal')
   z,=[u for u in p0['recorded_competitors']if u[:2]==['external',W]]
   require(p1['recorded_competitors']==[u for u in p0['recorded_competitors']if u!=z] and
        p1['unbounded_or_overlapping_recorded_competitors']==[u for u in p0['unbounded_or_overlapping_recorded_competitors']if u!=z] and
        r1['open_external_competitors']==[u for u in r0['open_external_competitors']if u!=z[1:3]] and
        len(p1['unbounded_or_overlapping_recorded_competitors'])==(0 if lane=='cond'else 7),
        'a different external comparison has been removed')
   expect=REP if lane=='cond' else None
   require(p0['status']==BEFORE and p1['status']==r1['current_recorded_pool_status']==(AFTER if expect else BEFORE) and r1[K]==p1['strict_recorded_representative']==expect and
      r0['documented_candidates']==r1['documented_candidates'] and
      all(x[-1]<p1['representative_F_lower']for x in p1['recorded_competitors'])==(lane=='cond'),
      'candidate interval, model completeness or exact computed leader drift')
  gs=db.execute('select rank_table,model,payload from '+T+' order by rank_table').fetchall()
  require(len(gs)==2 and all(m==M and json.loads(p)['lane']==lane and json.loads(p)['no_lexical_identity_created']for t,m,p in gs),
      'new provenance ledger differs')
  require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),new_strict_recorded_models=int(lane=='cond'),exact_comparisons_removed=1,global_certifications=0,
     protected_ids_and_frequency_unchanged=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane');a=p.parse_args()
 print(canon(run(a.old,a.new,a.lane)))

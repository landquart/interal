#!/usr/bin/env python3
"""Check all archived tables and the exact two English scoped rank removals."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v118_exact_accrue_destroy_rank_guards import T,M,RANKS
def run(old,new,lane):
 touched=set(RANKS)|{'stage643_current_recorded_pool'}
 with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True)as db:
  db.execute('attach ? as prev',(old.resolve().as_uri()+'?mode=ro',))
  names=lambda s:dict(db.execute(f"select name,sql from {s}.sqlite_schema where name not like 'sqlite_%'"))
  a,b=names('prev'),names('main');require(b.keys()-a.keys()=={T} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
  for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   q='"'+t+'"';cond=' where model not in (?,?)'if t in touched else '';args=tuple(M.values())if cond else ()
   require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q+cond,args),db.execute('select * from main.'+q+cond,args))),
      'altered old data beyond the two exact local comparisons: '+t)
  for w,m in M.items():
   for t in RANKS:
    p=f"select payload from {{}}.stage643_current_recorded_pool where model=? and rank_table=?"
    q=f"select payload from {{}}.{t} where model=?"
    p0,p1=[json.loads(db.execute(p.format(z),(m,t)).fetchone()[0])for z in ('prev','main')]
    r0,r1=[json.loads(db.execute(q.format(z),(m,)).fetchone()[0])for z in ('prev','main')]
    require(set(p0)==set(p1) and set(r0)==set(r1) and {k for k in p0 if p0[k]!=p1[k]}=={'recorded_competitors','unbounded_or_overlapping_recorded_competitors'} and
      {k for k in r0 if r0[k]!=r1[k]}=={'open_external_competitors'} and not p1['global_certified']and not p1['strict_recorded_representative'],
      'modified a non-target ranking field')
    z,=[u for u in p0['recorded_competitors']if u[:2]==['external',w]]
    require(p1['recorded_competitors']==[u for u in p0['recorded_competitors']if u!=z] and
        p1['unbounded_or_overlapping_recorded_competitors']==[u for u in p0['unbounded_or_overlapping_recorded_competitors']if u!=z] and
        r1['open_external_competitors']==[u for u in r0['open_external_competitors']if u!=z[1:3]] and
        len(p1['unbounded_or_overlapping_recorded_competitors'])==(1 if w=='accrue'and lane=='cond'else 2),
        'an unrelated external or internal comparison disappeared')
  gs=db.execute('select rank_table,model,payload from '+T+' order by rank_table').fetchall()
  require(len(gs)==4 and all(m in set(M.values()) and json.loads(p)['lane']==lane and json.loads(p)['inventory_memberships_frequencies_unchanged']for t,m,p in gs),
      'new provenance scope differs')
  require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),new_strict_recorded_models=0,exact_comparisons_removed=2,global_certifications=0,
     protected_ids_and_frequency_unchanged=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
 a=p.parse_args();print(canon(run(a.old,a.new,a.lane)))

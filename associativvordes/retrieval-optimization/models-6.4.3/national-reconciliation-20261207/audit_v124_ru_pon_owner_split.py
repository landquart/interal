#!/usr/bin/env python3
"""Independent full SQLite diff of the scoped post-root formative correction."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v124_ru_pon_owner_split import OLD,NEW,FORM,RANK,KEY,X,one
def check(base,after,lane):
 uri=lambda p:p.resolve().as_uri()+'?mode=ro&immutable=1'
 with sqlite3.connect(uri(after),uri=True)as db:
  db.execute('attach ? as prev',(uri(base),))
  def table(src):return dict(db.execute(f"select name,sql from {src}.sqlite_schema where name not like 'sqlite_%'"))
  a,b=table('prev'),table('main')
  require(b.keys()-a.keys()=={X} and all(b[k]==v for k,v in a.items()),'dictionary schema drift')
  changed={'model':(1,2),**{t:(1,2)for t in RANK},'stage643_current_recorded_pool':(2,4),'binding':(2,2),'membership':(2,2)}
  ignored={OLD,*NEW.values()}
  scopes={'et11:membership:9222','et11:membership:9223'}
  checks={}
  for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   q='"'+t+'"'; count=0
   if t in changed:
    k='membership_id'if t=='binding' else 'id'if t in {'model','membership'} else 'model'
    ids=tuple(sorted(scopes if t in {'binding','membership'} else ignored))
    p=k+' in ('+','.join('?'for _ in ids)+')'
    l=db.execute('select * from prev.'+q+' where '+p,ids).fetchall();r=db.execute('select * from main.'+q+' where '+p,ids).fetchall()
    require((len(l),len(r))==changed[t],'correction edits outside staged target '+t); checks[t]=[len(l),len(r)]
    sql=lambda d:'select * from '+d+'.'+q+' where not ('+p+')'
   else:sql=lambda d:'select * from '+d+'.'+q;ids=()
   require(all(l==r for l,r in itertools.zip_longest(db.execute(sql('prev'),ids),db.execute(sql('main'),ids))),'unrelated table row changed '+t)
  legacy,=one(db,'select payload from '+X+' where legacy_model=?',(OLD,))
  zz=json.loads(legacy); require(zz['lane']==lane and zz['no_broad_prefix_alias'],'archive wrong lane')
  require(len(db.execute('select * from '+X).fetchall())==1,'unknown full scope')
  require(zz['unassigned_old_external']['archived_exclusion_decision']['row']['membership_id']=='et11:membership:9231','previous exclusion omitted')
  o,u=zz['unassigned_old_external']['bare_original_comparator']['confirmed_F_floor'],zz['unassigned_old_external']['bare_original_comparator']['current_F_upper']
  require((o,u)==(50.58106923326996,55.65300519442191),'old comparer or frequency not preserved')
  for i,key in NEW.items():
   mid=f'et11:membership:{i}';lex=f'et11:lexeme:{i}'
   before=one(db,'select * from prev.binding where membership_id=?',(mid,))
   now=one(db,'select * from main.binding where membership_id=?',(mid,))
   require(before[1]==OLD and now[1]==key and before[:1]+before[2:]==now[:1]+now[2:],'not an exact reassignment')
   xs=one(db,'select payload from model where id=?',(key,))[0]
   require(json.loads(xs)['first_postroot_formative']==FORM[i],'corrected branch not executable')
   for t in RANK:
    r=json.loads(one(db,'select payload from '+t+' where model=?',(key,))[0])
    p=json.loads(one(db,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(key,t))[0])
    require(r['documented_representative']==lex and r['frequency_bounds']==list(now[2:4]) and
     p['status']=='coverage_recheck_required' and not p['recorded_competitors'] and p['strict_recorded_representative'] is None and r[KEY] is None
     and not r['global_certified']and not p['global_certified'],'unjustified winner after split')
  return dict(lane=lane,input_sha256=digest(base),output_sha256=digest(after),exact_scoped_branch_changes=checks,
    archived_exclusion_and_previous_comparison_saved=True,all_unrelated_data_and_IPM_unchanged=True,complete_certifications_added=0)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
 a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

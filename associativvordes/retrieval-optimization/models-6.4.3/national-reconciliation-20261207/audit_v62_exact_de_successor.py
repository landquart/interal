#!/usr/bin/env python3
"""Check all original tables and recalculate every intended local rank guard independently."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v62_exact_german_successor_prior_rank_guards'
R={'stage643_working_rank','stage643_model_rank'}
P='stage643_current_recorded_pool'
S='strict_representative_within_documented_and_recorded_residual_pool'
def check(old,new,lane):
 with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
  db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
  defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
  a,b=defs('old'),defs('main')
  require(b.keys()-a.keys()=={T} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
  rows=list(db.execute('select rank_table,model,payload from '+T)); mods=sorted({m for _,m,_ in rows})
  require(len(rows)==14 and len(mods)==7 and {t for t,_,_ in rows}==R,'wrong exact comparison scope')
  table_n=0
  for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   q='"'+t+'"'
   filt=f" where model not in ({','.join('?'*len(mods))})" if t in R|{P} else ''
   args=mods if filt else ()
   require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from old.'+q+filt,args),
                     db.execute('select * from main.'+q+filt,args))),'non-target data changed: '+t)
   table_n+=1
  cert=collections.defaultdict(dict)
  cuts=collections.Counter()
  for t,m,j in rows:
   x=json.loads(j);require(x['lane']==lane and x['rank_table']==t and x['model']==m and x['language']=='de' and
        not x['member_or_frequency_changed'] and not x['global_certified'] and not x['coverage_complete'],'rank guard scope drift')
   def get(d):
    return [json.loads(db.execute(q,(m,)).fetchone()[0]) for q in (
        f'select payload from {d}.{t} where model=?',f"select payload from {d}.{P} where model=? and rank_table='{t}'")]
   r0,p0=get('old');r1,p1=get('main')
   cut=x['exact_removed_ordinals']
   old_rows=p0['recorded_competitors']; dropped=[old_rows[i] for i in cut]
   require(len(cut)==len(set(cut)) and dropped==x['exact_removed_comparison_rows'] and
        all(y[0]=='prior:newer_open' and y[1] is None for y in dropped),'unverified rank removal')
   old_prior=[['newer_open',None,y[3]] for y in dropped]; remain=[y for i,y in enumerate(old_rows) if i not in cut]
   require(len(r0['open_prior_competitors'])-len(r1['open_prior_competitors'])==len(dropped),'missing exact prior guard')
   r0['open_prior_competitors']=[z for z in r0['open_prior_competitors'] if z not in old_prior]
   xcut=[z for z in p0['unbounded_or_overlapping_recorded_competitors'] if z not in dropped]
   f=p0['representative_F_lower']
   require(xcut==[z for z in remain if f is None or z[3]>=f],'strict inequality incorrectly applied')
   status=('documented_intervals_overlap' if not p0['documented_representative'] else
      'coverage_recheck_required' if r0['new_or_changed_model_competitor_coverage_requires_recheck'] else
      'recorded_competitor_not_strictly_bounded' if xcut else 'unique_in_documented_and_current_recorded_pool')
   newwin=p0['documented_representative'] if status.startswith('unique_in_') else None
   p0.update(recorded_competitors=remain,unbounded_or_overlapping_recorded_competitors=xcut,strict_recorded_representative=newwin,status=status)
   r0.update(current_recorded_pool_status=status,**{S:newwin})
   require(r0==r1 and p0==p1,'other than intended German prior rank fields changed')
   if newwin:cert[t][m]=newwin
   cuts[t]+=len(dropped)
  require(cuts==dict.fromkeys(R,13) and cert['stage643_model_rank']==cert['stage643_working_rank']
          and len(cert['stage643_model_rank'])=={'less':5,'cond':6}[lane],'strict current projection counts differ')
  require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return dict(lane=lane,prior_tables_inspected=table_n,input_sha256=digest(old),output_sha256=digest(new),retired_exact_legacy_comparisons=13,
              member_freq_changes=0,strict_certifications_added=len(cert['stage643_model_rank']),no_global_certification=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
 a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

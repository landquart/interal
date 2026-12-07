#!/usr/bin/env python3
"""Independent all-table audit of the exact Sonderkurs historical comparison correction."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
TARGET='stage643:model:curr:de:prefix:out:ex'
EVIDENCE='stage643_v60_exact_sonderkurs_prior_rank_guards'
RANKS={'stage643_working_rank','stage643_model_rank'}
POOL='stage643_current_recorded_pool'
WIN='et11:lexeme:3275'
def check(old,new,lane):
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('old'),defs('main')
        require(b.keys()-a.keys()=={EVIDENCE} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
        role_records=list(db.execute('select rank_table,model,payload from '+EVIDENCE))
        require(len(role_records)==2 and {t for t,_,_ in role_records}==RANKS,'missing comparison provenance')
        for t,m,s in role_records:
            x=json.loads(s)
            require(m==TARGET==x['model'] and x['rank_table']==t and x['lane']==lane
                    and x['new_strict_recorded_representative']==WIN and not x['member_or_frequency_changed'] and x['no_global_certification'],'wrong guard scope')
            rows=x['exact_removed_comparison_rows']
            require(len(rows)==2 and all(r[:2]==['prior:newer_open',None] for r in rows),'non-target guard')
        tables=0
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            filt=' where model<>?' if t in RANKS|{POOL} else ''
            args=(TARGET,) if filt else ()
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from old.'+q+filt,args),
                     db.execute('select * from main.'+q+filt,args))),'non-target data changed: '+t)
            tables+=1
        for t in RANKS:
            def vals(src):
                r=db.execute(f'select payload from {src}.{t} where model=?',(TARGET,)).fetchall()
                p=db.execute(f'select payload from {src}.{POOL} where model=? and rank_table=?',(TARGET,t)).fetchall()
                require(len(r)==len(p)==1,'target rank model identity changed')
                return json.loads(r[0][0]),json.loads(p[0][0])
            r0,p0=vals('old');r1,p1=vals('main')
            require(len(r0['open_prior_competitors'])==2 and all(x[:2]==['newer_open',None] for x in r0['open_prior_competitors']),
                    'wrong exact older comparison context')
            require(len(p0['recorded_competitors'])==2 and p0['recorded_competitors']==p0['unbounded_or_overlapping_recorded_competitors']
                    and all(x[:2]==['prior:newer_open',None] for x in p0['recorded_competitors']),'wrong old envelope')
            require(r0['documented_representative']==p0['documented_representative']==WIN,'unexpected documented representative')
            require(not (r0['strict_representative_within_documented_and_recorded_residual_pool'] or p0['strict_recorded_representative'])
                    and r0['current_recorded_pool_status']==p0['status']=='recorded_competitor_not_strictly_bounded',
                    'previous certification context changed')
            r0.update(open_prior_competitors=[],strict_representative_within_documented_and_recorded_residual_pool=WIN,
                      current_recorded_pool_status='unique_in_documented_and_current_recorded_pool')
            p0.update(recorded_competitors=[],unbounded_or_overlapping_recorded_competitors=[],strict_recorded_representative=WIN,
                      status='unique_in_documented_and_current_recorded_pool')
            require(r0==r1 and p0==p1 and not p1['global_certified'] and not p1['coverage_complete'],'other rank or membership changed')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_inspected=tables,input_sha256=digest(old),output_sha256=digest(new),
                    exact_rank_entries_retired=2,other_models_changed=0,member_freq_changes=0,strict_certifications_added=1)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

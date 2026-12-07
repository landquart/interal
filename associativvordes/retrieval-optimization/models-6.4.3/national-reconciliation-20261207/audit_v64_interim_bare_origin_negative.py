#!/usr/bin/env python3
"""Independent all-table audit of the exact Interim origin-only model comparison correction."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
TARGET='stage643:model:inter:de:latin-pivot:intervallum'
EVIDENCE='stage643_v64_interim_exact_prior_origin_rank_guards'
RANKS={'stage643_working_rank','stage643_model_rank'}
POOL='stage643_current_recorded_pool'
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
                    and x['no_membership_freq_or_coverage_change'] and x['untyped_bare_origins_preserved_as_provenance_only'] and not x['strict_certification_added'],'wrong guard scope')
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
            require(len(p0['recorded_competitors'])==3 and p0['recorded_competitors']==p0['unbounded_or_overlapping_recorded_competitors'],
                    'initial interval envelope not the expected complete data')
            rest=[z for z in p0['recorded_competitors'] if z[:2]!=['prior:newer_open',None]]
            require(len(rest)==1 and rest[0][1]=='intervallisch\tadj' and rest[0][-1]>=p0['representative_F_lower'],
                    'the live typed competitor still jointly needs coverage')
            r0['open_prior_competitors']=[]
            p0['recorded_competitors']=rest
            p0['unbounded_or_overlapping_recorded_competitors']=rest
            require(r0==r1 and p0==p1 and not p1['global_certified'] and not p1['coverage_complete'] and not p1['strict_recorded_representative'],
                    'other rank or membership changed')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_inspected=tables,input_sha256=digest(old),output_sha256=digest(new),
                    exact_rank_entries_retired=2,other_models_changed=0,member_freq_changes=0,strict_certifications_added=0)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

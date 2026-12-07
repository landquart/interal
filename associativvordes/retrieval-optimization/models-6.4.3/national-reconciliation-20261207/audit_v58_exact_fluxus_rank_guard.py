#!/usr/bin/env python3
"""Independent all-table audit of the narrow three-competitor FLU correction."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
TARGET='stage643:model:flu:en:latin-pivot:fluctus'
EVIDENCE='stage643_v58_exact_wrong_latin_donor_rank_guards'
RANKS={'stage643_working_rank','stage643_model_rank'}
POOL='stage643_current_recorded_pool'
REFS={w+'\tnoun' for w in ('fluxbrane','fluxonium','fluxtube')}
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
                    and x['scope_only_wrong_model_no_membership_frequency_or_spelling_change'],'wrong guard scope')
            rows=x['exact_removed_comparison_rows']
            require(len(rows)==3 and {r[1] for r in rows}==REFS and all(r[0]=='external' for r in rows),'non-target guard')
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
            e=lambda x:[row for row in x if row[0] not in REFS]
            f=lambda x:[row for row in x if row[1] not in REFS or row[0]!='external']
            require(len(r0['open_external_competitors'])-len(r1['open_external_competitors'])==3,
                    'did not retire exactly three rank comparisons')
            r0['open_external_competitors']=e(r0['open_external_competitors'])
            require(r0==r1,'another historical ranking field changed')
            for k in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors'):
                require(len(p0[k])==8 and len(p1[k])==5,'wrong comparison envelope')
                p0[k]=f(p0[k])
            require(p0==p1 and not p1['global_certified'] and not p1['strict_recorded_representative'],
                    'frequency, coverage, or status changed')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_inspected=tables,input_sha256=digest(old),output_sha256=digest(new),
                    exact_rank_entries_retired=3,other_models_changed=0,member_freq_changes=0,strict_certifications_added=0)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

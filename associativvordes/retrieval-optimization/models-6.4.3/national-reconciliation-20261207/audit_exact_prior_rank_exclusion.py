#!/usr/bin/env python3
"""Independent full row audit of the narrow rank-only owner exclusion replay."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from reconcile_national_formation import canon, digest, require

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
SCOPE='et11:membership:822'
LOG='stage643_exact_prior_rank_exclusion'

def audit(before, after):
    db=sqlite3.connect(after.resolve().as_uri()+'?mode=ro',uri=True)
    db.execute('attach ? as old',(before.resolve().as_uri()+'?mode=ro',))
    old={x[0]:x[1] for x in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
    new={x[0]:x[1] for x in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
    require(set(new)-set(old)=={LOG} and all(new[k]==v for k,v in old.items()),'unplanned schema drift')
    expect={(t,m):json.loads(p) for t,m,p in db.execute('select * from '+LOG)}
    actual=set(); unaffected=0
    for table, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
        q='"'+table.replace('"','""')+'"'
        used=0
        for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q)):
            if a==b: continue
            require(a is not None and b is not None and a[:-1]==b[:-1],'row count or ID changed in '+table)
            x,y=map(json.loads,(a[-1],b[-1]))
            if table in TABS:
                k=table,a[0]
                v=expect[k]
                require(y==v['rank'],'unlogged rank payload change')
                c=x['open_internal_competitors'];d=y['open_internal_competitors']
                require(d==[r for r in c if r[0]!=SCOPE] and len(c)-len(d)==1,'removed another competition scope')
                require({k:v for k,v in x.items() if k not in {KEY,'open_internal_competitors','current_recorded_pool_status'}}==
                        {k:v for k,v in y.items() if k not in {KEY,'open_internal_competitors','current_recorded_pool_status'}},'other rank proofs drift')
                actual.add(k)
            elif table=='stage643_current_recorded_pool':
                k=a[0],a[1]
                v=expect[k]
                require(y==v['pool'],'unlogged recorded payload change')
                require(y['recorded_competitors']==[r for r in x['recorded_competitors'] if r[:2]!=['internal',SCOPE]],'removed non-scope bound')
                winner=y['strict_recorded_representative']
                if winner:
                    floor=y['representative_F_lower']
                    require(winner==y['documented_representative'] and floor is not None and
                            all(floor>r[3] for r in y['recorded_competitors']),'not strictly above every recorded upper')
                require(not y['global_certified'] and not y['coverage_complete'],'invented global precision')
            else: raise ValueError('unplanned change in '+table)
            used+=1
        if not used: unaffected+=1
    require(actual==set(expect),'rank delta differs from exact guard')
    require(db.execute('pragma foreign_key_check').fetchall()==[],'FK failure')
    return dict(input_sha256=digest(before),output_sha256=digest(after),unchanged_original_tables=unaffected,
                changed_rank_rows=len(actual),actual_global_certified=0,all_rows_audited=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('before',type=Path);p.add_argument('after',type=Path)
    a=p.parse_args()
    print(canon(audit(a.before,a.after)))

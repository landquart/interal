#!/usr/bin/env python3
"""Compare all original tables against exact ID/column allowance."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from suspend_stale_owner_excluded_binding import SCOPE, LEX, MODEL, TABS
from reconcile_national_formation import canon, digest, require

def audit(before, after):
    c=sqlite3.connect(after.resolve().as_uri()+'?mode=ro',uri=True)
    c.execute('attach ? as old',(before.resolve().as_uri()+'?mode=ro',))
    old={x[0]:x[1] for x in c.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
    new={x[0]:x[1] for x in c.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
    require(set(new)-set(old)=={'stage643_owner_scope_reapplication'} and all(new[k]==v for k,v in old.items()),'unplanned schema drift')
    # Exclude only the audited row keys from the equality scan.
    scopes={'suspended_experimental_binding':('scope',SCOPE,-1),
            'residual':('id',SCOPE,-1),'binding':('membership_id',SCOPE,1),
            'model':('id',MODEL,0),'stage643_current_recorded_pool':('model',MODEL,0),
            **{t:('model',MODEL,0) for t in TABS}}
    unchanged=0
    for table, in c.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
        q='"'+table.replace('"','""')+'"'
        if table in scopes:
            k,v,c_diff=scopes[table]
            require(c.execute('select count(*) from old.'+q).fetchone()[0]-
                    c.execute('select count(*) from main.'+q).fetchone()[0]==c_diff,'unexpected row count')
            cond=' where '+k+' != ?'
            params=(v,)
        else: cond,params='',()
        require(all(a==b for a,b in itertools.zip_longest(
                        c.execute('select * from old.'+q+cond,params),
                        c.execute('select * from main.'+q+cond,params))),
                'unplanned row change in '+table)
        if table not in scopes: unchanged+=1
    old_binding=c.execute('select * from old.binding where membership_id=?',(SCOPE,)).fetchone()
    frozen=c.execute('select binding_payload from suspended_experimental_binding where scope=?',(SCOPE,)).fetchone()
    require(frozen and list(old_binding)==json.loads(frozen[0]),'reversible binding absent')
    require(c.execute('select protected from residual where id=?',(SCOPE,)).fetchone()==(1,),'protected guard missing')
    require(c.execute('select 1 from binding where membership_id=?',(SCOPE,)).fetchone() is None,'binding remains active')
    for t in TABS:
        r=json.loads(c.execute('select payload from '+t+' where model=?',(MODEL,)).fetchone()[0])
        b=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,MODEL)).fetchone()[0])
        require(all(x['lexeme']!=LEX for x in r['documented_candidates']) and
                b['documented_representative']=='et11:lexeme:1116' and
                not b['strict_recorded_representative'] and not b['global_certified'] and
                b['unbounded_or_overlapping_recorded_competitors'],
                'wrong rank after owner restoration')
    require(c.execute('pragma foreign_key_check').fetchall()==[],'FK failure')
    return dict(input_sha256=digest(before),output_sha256=digest(after),unchanged_tables=unchanged,
                row_exact_audit=True,membership_lexeme_sense_unchanged=True,active_binding_count_delta=-1,
                all_source_frequencies_preserved=True,global_claims=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);a=p.parse_args()
    print(canon(audit(a.before,a.after)))

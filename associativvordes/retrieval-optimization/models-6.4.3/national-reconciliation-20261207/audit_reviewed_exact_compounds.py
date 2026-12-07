#!/usr/bin/env python3
"""Independent relational check: only the exact three roles disappear from both rank tables."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require

T='stage643_v34_verified_national_scoped_compound_readings'
G='stage643_v34_exact_deformation_rank_guard'
C='stage643_current_recorded_pool'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:anim:en:-ation:process'

def check(before,after,lane):
    with sqlite3.connect(after.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as prev',(before.resolve().as_uri()+'?mode=ro',))
        defs=lambda d: dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('prev'),defs('main')
        require(b.keys()-a.keys()=={T,G} and all(b[k]==v for k,v in a.items()),'schema drift')
        prior_tables=0
        for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            filt=(" where model <> ?") if t in (*R,C) else ''
            args=(M,) if filt else ()
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q+filt,args),
                        db.execute('select * from main.'+q+filt,args))),'out-of-scope change: '+t)
            prior_tables+=1
        rs=db.execute('select rank_table,payload from '+G+' where model=?',(M,)).fetchall()
        require({t for t,_ in rs}==set(R) and len(rs)==2,'rank guards missing')
        for t,s in rs:
            g=json.loads(s); cut=g['exact_removed_comparison_rows']; keys=[i[:2] for i in cut]
            require(set(map(tuple,keys))=={('external','suitmation'),('external','suitmation\tnoun'),('prior:outside_open',None)}
                    and len(cut)==3,'wrong comparison roles')
            x,y=[json.loads(db.execute('select payload from '+d+'.'+C+' where model=? and rank_table=?',(M,t)).fetchone()[0]) for d in ('prev','main')]
            exp=[k for k in x['recorded_competitors'] if k not in cut]
            require(len(exp)==len(x['recorded_competitors'])-3,'exact row occurrence wrong')
            x['recorded_competitors']=exp
            x['unbounded_or_overlapping_recorded_competitors']=[k for k in exp if x['representative_F_lower'] is None or k[3]>=x['representative_F_lower']]
            require(x==y and not y['global_certified'] and y['strict_recorded_representative'] is None,'unplanned pool change')
            x,y=[json.loads(db.execute('select payload from '+d+'.'+t+' where model=?',(M,)).fetchone()[0]) for d in ('prev','main')]
            x['open_external_competitors']=[k for k in x['open_external_competitors'] if k[0] not in ('suitmation','suitmation\tnoun')]
            a,=[k for k in cut if k[0]=='prior:outside_open']
            x['open_prior_competitors'].remove(['outside_open',None,a[3]])
            require(x==y and g['retain_other_anonymous_prior'] in y['open_prior_competitors'],'unplanned rank change')
        counts=collections.Counter()
        for m,r,n,z in db.execute('select * from '+T):
            z=json.loads(z)
            require(z['lane']==lane and z['other_readings_remain_open'] and not any(z[k] for k in
                    ('membership_admitted','frequency_changed','rank_mutated')),'unplanned proof scope')
            counts[z['language']]+=1
            if z['language']=='en':require(r==z['word']+'\t'+z['pos'],'typed EN mismatch')
            else:require(r==z['word'] and z['original_rank_reference_kept_untyped'],'DE bare form merged')
        require(dict(counts)==({'en':206,'de':8} if lane=='less' else {'en':141,'de':4}),'unexpected proof totals')
        require(not db.execute("select 1 from membership where id='et11:membership:7940'").fetchone(),'owner exclusion reopened')
        return dict(lane=lane,counts=dict(counts),prior_tables_audited=prior_tables,exact_rank_roles_removed=3,
                    membership_and_ipm_untouched=True,input_sha256=digest(before),output_sha256=digest(after),global_certifications=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.before,a.after,a.lane)))

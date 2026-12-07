#!/usr/bin/env python3
"""Independent scoped relational difference and unchanged surrounding comparisons."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v36_exact_specialist_morphology_readings'
G='stage643_v36_verified_typed_deformation_rank_guards'
C='stage643_current_recorded_pool'
R=('stage643_model_rank','stage643_working_rank')
S={'stage643:model:liber:en:latin-pivot:libertas':'libtard','stage643:model:mov:en:prefix:out:ex':'emocore'}

def audit(before,after,lane):
    with sqlite3.connect(after.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(before.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('old'),defs('main')
        require(b.keys()-a.keys()=={T,G} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
        prior=0
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            filt=' where model not in (?,?)' if t in (*R,C) else ''
            args=tuple(S) if filt else ()
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from old.'+q+filt,args),
                     db.execute('select * from main.'+q+filt,args))),'unplanned table changes: '+t)
            prior+=1
        g={(t,m):json.loads(p) for t,m,p in db.execute('select * from '+G)}
        require(set(g)==set(itertools.product(R,S)),'rank drift occurred in additional models')
        for (t,m),q in g.items():
            w=S[m]; rem,=q['exact_removed_comparison_rows']
            require(rem[:2]==['external',w+'\tnoun'],'removed more than the exact typed comparator')
            a,b=[json.loads(db.execute('select payload from '+d+'.'+C+' where model=? and rank_table=?',(m,t)).fetchone()[0]) for d in ('old','main')]
            require(a['recorded_competitors'].count(rem)==1,'ambiguous original comparator')
            a['recorded_competitors'].remove(rem)
            a['unbounded_or_overlapping_recorded_competitors']=[z for z in a['unbounded_or_overlapping_recorded_competitors'] if z!=rem]
            require(a==b and not b['global_certified'] and (w!='emocore' or any(z[:2]==['external','emocore'] for z in a['recorded_competitors'])),
                    'other comparison or status was not preserved')
            a,b=[json.loads(db.execute('select payload from '+d+'.'+t+' where model=?',(m,)).fetchone()[0]) for d in ('old','main')]
            require(a['open_external_competitors'].count(rem[1:3])==1,'wrong rank cohort')
            a['open_external_competitors'].remove(rem[1:3]);require(a==b,'unplanned rank effect')
        proof=db.execute('select * from '+T).fetchall()
        counts={}
        for m,r,n,p in proof:
            q=json.loads(p)
            require(q['lane']==lane and r==q['word']+'\t'+q['pos'] and not (q['rank_mutated'] or q['membership_admitted'] or q['frequency_changed'])
                    and all(x['model']==m for x in q['projection_refs']),'technical proof not limited to exact source role')
            counts[q['language']]=counts.get(q['language'],0)+1
        require(counts==({'en':8} if lane=='less' else {'en':5,'de':1}),'technical packet scope census drift')
        return dict(lane=lane,prior_tables=prior,typed_rank_roles_removed=2,shared_and_untyped_retained=True,
                    documentary_readings=counts,no_unexpected_mutation=True,output_sha256=digest(after))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.before,a.after,a.lane)))

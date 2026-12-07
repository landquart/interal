#!/usr/bin/env python3
"""Independent all-table audit of two typed clipping comparisons and exact evidence."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v39_exact_english_family_graph_readings'
G='stage643_v39_verified_exact_typed_root_guards'
P='stage643_v39_protected_existent_original_evidence'
C='stage643_current_recorded_pool'
R=('stage643_model_rank','stage643_working_rank')
S={'stage643:model:fac:en:latin-pivot:beneficus':'beneceptor','stage643:model:merc:en:prefix:together:con':'CM'}
def check(before,after,lane):
    with sqlite3.connect(after.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(before.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('old'),defs('main')
        require(b.keys()-a.keys()=={T,G,P} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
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
            require(a==b and not b['global_certified'] and b['unbounded_or_overlapping_recorded_competitors'],
                    'other comparison or status was not preserved')
            a,b=[json.loads(db.execute('select payload from '+d+'.'+t+' where model=?',(m,)).fetchone()[0]) for d in ('old','main')]
            require(a['open_external_competitors'].count(rem[1:3])==1,'wrong rank cohort')
            a['open_external_competitors'].remove(rem[1:3]);require(a==b,'unplanned rank effect')
        proof=db.execute('select * from '+T).fetchall(); counts=collections.Counter(); fam=collections.Counter()
        for m,r,n,p in proof:
            q=json.loads(p)
            require(q['lane']==lane and r==q['word']+'\t'+q['pos'] and not (q['rank_mutated'] or q['membership_admitted'] or q['frequency_changed'])
                    and all(x.get('model',x.get('target_model'))==m for x in q['projection_refs']),'documentary role transferred or mutated')
            counts[q['classification']]+=1;fam[m.split(':')[2]]+=1
        require(sum(counts.values())==({'less':67,'cond':53}[lane]) and
                counts['hold_sense_or_first_event_not_exclusive']==({'less':4,'cond':3}[lane]),'role/hold census drift')
        d,=db.execute('select payload from '+P).fetchone();orig=json.loads(d)
        require(orig['scope']=='et11:membership:3975' and len(orig['prior_model_hypotheses_retained'])==2 and
                orig['status']=='protected_historical_route_unmodified','upstream protected alternative dropped')
        return dict(lane=lane,prior_tables=prior,typed_rank_roles_removed=2,remaining_overlapping_models_still_open=True,
                    documentary_readings=dict(counts),family_breakdown=dict(fam),no_unexpected_mutation=True,output_sha256=digest(after))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.before,a.after,a.lane)))

#!/usr/bin/env python3
"""Independent all-table proof confinement and checks for five protected scopes."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v38_exact_variant_and_compound_scope'
P='stage643_v38_protected_original_historical_study'
IDS={f'et11:membership:{k}' for k in (3655,3975,4210,4217,4225)}
def check(old,new,lane):
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as prev',(old.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('prev'),defs('main')
        require(b.keys()-a.keys()=={T,P} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
        tables=0
        for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q),db.execute('select * from main.'+q))),
                    'data changed outside these exact evidence tables: '+t)
            tables+=1
        counts=collections.Counter(); projections=0
        for m,r,n,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and r==q['word']+'\t'+q['pos'] and bool(n),'embedded proof key drift')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_mutated'))
                    and q['other_readings_remain_open'],'unsafe proof scope')
            links=q['projection_refs'];require(all(x.get('model')==m for x in links),'projection received unrelated model')
            require(len(links)==len({x.get('rank_table','stage643_model_rank') for x in links}),'double count of ranking scope')
            if q['word']=='sensibilities':
                require(q['classification'].startswith('hold') and len(links)==1 and links[0]['rank_eligible_identity_unresolved'],'plural or voice conflation')
            counts[q['language']]+=1; projections+=len(links)
        holds={s:json.loads(p) for s,p in db.execute('select scope,payload from '+P)}
        require(holds.keys()==IDS,'protected-scope metadata census altered')
        for s,q in holds.items():
            r=json.loads(db.execute('select payload from direct_model_review where scope=?',(s,)).fetchone()[0])
            require(q['protected_preference_retained']==r['preferred_model'] and q['prior_model_hypotheses_retained']==r['retained_model_choices'],
                    'old hypothesis no longer held')
        indi=holds['et11:membership:3655']
        require(len(indi['source_hypotheses'])==2 and 'supersedes' in indi['assigned_finding'] and
                any(q.get('source_filename')=='few644.png' for q in indi['source_evidence']),'explicit contested original edge gone')
        expect={'less':({'de':2},4),'cond':({'en':1},1)}[lane]
        require((dict(counts),projections)==expect,'wrong applied proof tally')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_language=dict(counts),protected_attributions=len(holds),
                    exact_rank_projections=projections,input_sha256=digest(old),output_sha256=digest(new),new_admission_rank_or_ipm=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

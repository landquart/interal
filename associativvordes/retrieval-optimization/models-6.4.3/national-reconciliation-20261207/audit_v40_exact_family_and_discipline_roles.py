#!/usr/bin/env python3
"""Independent all-table proof confinement; positive, contrast and protected roles separate."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v40_exact_family_and_discipline_roles'
D='stage643_v40_de_exact_technical_reading_holds'
P='stage643_v40_protected_source_observations'
def check(old,new,lane):
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as prev',(old.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('prev'),defs('main')
        require(b.keys()-a.keys()=={T,D,P} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
        tables=0
        for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q),db.execute('select * from main.'+q))),
                    'data changed outside these exact evidence tables: '+t)
            tables+=1
        counts=collections.Counter(); projections=0;roles=collections.Counter()
        for m,r,n,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and r==q['word']+'\t'+q['pos'] and bool(n),'embedded proof key drift')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_mutated'))
                    and q['other_readings_remain_open'],'unsafe proof scope')
            links=q['projection_refs'];require(all(x.get('model')==m for x in links),'projection received unrelated model')
            require(len(links)==len({x.get('rank_table','stage643_model_rank') for x in links}),'double count of ranking scope')
            counts[q['language']]+=1; projections+=len(links);roles[q['classification']]+=1
        expect={'less':({'en':34,'de':5},44),'cond':({'en':33,'de':3},39)}[lane]
        require((dict(counts),projections)==expect,'wrong applied proof tally')
        rows=list(db.execute('select * from '+D))
        require(len(rows)==6 and {x for x,_ in rows}=={'Klirrfaktor','Messstation','Intensivstation','quasistationär','Lichtspektrum','Sonolumineszenz'},
                'other German scope held or merged')
        for w,p in rows:
            h=json.loads(p)
            require(h['no_admission_frequency_or_rank_change'] and h['lane']==lane,'act beyond exact hold')
            if w=='Klirrfaktor':
                require(h['status']=='documented_numeric_ratio_not_exact_causal_base_scope','ratio became causal noun')
        obs={r['word']:r for _,p in db.execute('select * from '+P) if (r:=json.loads(p))}
        require(set(obs)=={'errant','cedural'},'wrong protected scope')
        require(obs['errant']['status'].endswith('no_active_model_unchanged') and len(obs['errant']['source_loci'])==4 and
                obs['cedural']['status'].endswith('formation_unresolved') and len(obs['cedural']['source_loci'])==2,
                'protected hold lifted without authority')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_language=dict(counts),by_classification=dict(roles),
                    exact_rank_projections=projections,input_sha256=digest(old),output_sha256=digest(new),new_admission_rank_or_ipm=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

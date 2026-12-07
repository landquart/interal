#!/usr/bin/env python3
"""Independent all-table and exact reading/projection verification."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v35_exact_donor_and_technical_native_readings'
def check(old,new,lane):
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as prev',(old.resolve().as_uri()+'?mode=ro',))
        defs=lambda d:dict(db.execute(f"select name,sql from {d}.sqlite_schema where name not like 'sqlite_%'"))
        a,b=defs('prev'),defs('main')
        require(b.keys()-a.keys()=={T} and all(b[k]==v for k,v in a.items()),'unplanned schema drift')
        tables=0
        for t, in db.execute("select name from prev.sqlite_schema where type='table' and name not like 'sqlite_%'"):
            q='"'+t+'"'
            require(all(x==y for x,y in itertools.zip_longest(db.execute('select * from prev.'+q),db.execute('select * from main.'+q))),
                    'data changed outside the proof table: '+t)
            tables+=1
        counts=collections.Counter(); projections=0;roles=collections.Counter()
        for m,r,n,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and q['model']==m and q['reference']==r==q['word']+'\t'+q['pos'] and bool(n),'embedded proof key drift')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_mutated'))
                    and q['other_readings_remain_open'],'unsafe proof scope')
            links=q['projection_refs']; require(len(links)==len({x.get('rank_table','stage643_model_rank') for x in links}),'double count of ranking scope')
            if q['language']=='en':
                require(n in {z.get('source_sense',z.get('dictionary_sense')) or 'en-line-slot:'+str(z['source_line'])+':'+str(z['source_slot']) for z in links},
                        'English homograph separated by identity not preserved')
            else:
                require(q['language']=='de' and all(z['sources'][0]['head']==q['word'] for z in links),'Duden study not scoped')
            counts[q['language']]+=1; projections+=len(links);roles[q['classification']]+=1
        expect={'less':({'en':38,'de':31},123),'cond':({'en':37,'de':7},73)}[lane]
        require((dict(counts),projections)==expect,'wrong applied proof tally')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_language=dict(counts),by_classification=dict(roles),
                    exact_rank_projections=projections,input_sha256=digest(old),output_sha256=digest(new),new_admission_rank_or_ipm=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

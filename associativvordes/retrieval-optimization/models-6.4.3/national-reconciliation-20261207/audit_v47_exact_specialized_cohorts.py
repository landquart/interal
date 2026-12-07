#!/usr/bin/env python3
"""Independent all-table audit of exact typed outside comparator formation witnesses."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v47_exact_institutional_change_and_specialized_cohorts'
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
                    'data changed outside exact parent annotations: '+t)
            tables+=1
        cls=collections.Counter()
        for m,r,s,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and q['language'] in {'en','de'} and r==q['word']+'\t'+q['pos'] and bool(s),
                    'invalid model/lexeme/POS scope')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_changed'))
                    and q['other_readings_remain_open'],'unsafe evidence transfer')
            cls[q['classification'].removeprefix('documented_exact_')]+=1
        require(sum(cls.values())=={'less':85,'cond':74}[lane],'wrong exact ledger role tally')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_status=dict(cls),input_sha256=digest(old),
                    output_sha256=digest(new),new_admission_rank_or_ipm=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

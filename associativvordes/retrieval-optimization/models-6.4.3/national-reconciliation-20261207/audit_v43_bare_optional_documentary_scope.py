#!/usr/bin/env python3
"""Independent all-table audit; exact POS never assigned to old bare or anonymous comparator."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v43_optional_bare_or_historical_source_loci'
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
                    'data changed outside bare annotations: '+t)
            tables+=1
        counts=collections.Counter(); cls=collections.Counter()
        for m,k,r,w,n,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and w==q['word'] and n and q['original_reference_POS'] is None and q['kind']==k,
                    'bare comparator upgraded to typed')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_changed','typed_binding_created','untyped_identity_resolved'))
                    and q['keep_alternate_readings'],'unsafe identity transfer')
            require((r==w and q['original_reference']==w) if k=='external' else
                    (k=='prior:outside_open' and r=='' and q['original_reference'] is None),'anonymous provenance widened')
            if q['scope_status']=='reuse_pointer_only_not_new_source':
                require(q['language']=='de' and not q['source_details']['new_scope_review_from_frozen_witness'],
                        'earlier typed role counted as a new proof')
            counts[q['language']]+=1;cls[q['scope_status']]+=1
        expect={'less':({'en':66,'de':20},9),'cond':({'en':49,'de':11},2)}[lane]
        require((dict(counts),cls['reuse_pointer_only_not_new_source'])==expect
                and cls['new_optional_exact_historical_source_reading']==2,'wrong optional role tally')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_language=dict(counts),by_status=dict(cls),input_sha256=digest(old),
                    output_sha256=digest(new),new_admission_rank_or_ipm=0,all_bare_and_typed_rows_independent=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

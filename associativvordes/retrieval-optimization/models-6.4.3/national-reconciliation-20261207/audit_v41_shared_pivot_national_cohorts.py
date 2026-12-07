#!/usr/bin/env python3
"""Independent all-table proof confinement; positive and unresolved senses kept apart."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
T='stage643_v41_exact_shared_primary_pivot_scopes'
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
                    'data changed outside these exact evidence tables: '+t)
            tables+=1
        counts=collections.Counter(); projections=0;roles=collections.Counter();holds=0
        contrasts=collections.defaultdict(set)
        for m,r,n,p in db.execute('select * from '+T):
            q=json.loads(p)
            require(q['lane']==lane and r==q['word']+'\t'+q['pos'] and bool(n),'embedded proof key drift')
            require(not any(q[k] for k in ('membership_admitted','frequency_changed','rank_mutated'))
                    and q['other_readings_remain_open'],'unsafe proof scope')
            links=q['projection_refs'];require(all(x.get('model')==m for x in links),'projection received unrelated model')
            require(len(links)==len({x.get('rank_table','stage643_model_rank') for x in links}),'double count of ranking scope')
            method=q['independent_evidence_scope']
            if method=='exact_state_date_polysemy_independent_historical_route':
                j=links[0]; proof,=j['exact_slots']
                slot,=proof['slots'];require(n==slot['sense_id'] and j['current_base_not_replaced_or_sense_reassigned'],
                        'individual historical comparator instead of broad homonym evidence required')
                contrasts[q['word']].add(proof['classification'])
            if q['language']=='de':
                require(len(links)==2 and all(x['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation'
                     for x in links),'German lexical role artificially promoted')
            if method=='independent_printed_motor_noun_exact_mechanical_or_vehicle_branch':
                require(links[0]['indexed_base_distinguished_not_alias']['pos']=='verb','mechanical noun merged into travel verb')
            if q['classification'].startswith('hold:'):holds+=1
            counts[q['language']]+=1; projections+=len(links);roles[method]+=1
        expect={'less':({'en':294,'de':34},362),'cond':({'en':292,'de':20},332)}[lane]
        require((dict(counts),projections)==expect and holds==72,'wrong applied proof tally')
        require(contrasts['nonstate'] and not any('fruit' in x for x in contrasts['afterdated']),'documented temporal/fruit or polity/status distinction lost')
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        return dict(lane=lane,prior_tables_identical=tables,by_language=dict(counts),by_source_group=dict(roles),exact_holds=holds,
                    exact_rank_projections=projections,input_sha256=digest(old),output_sha256=digest(new),new_admission_rank_or_ipm=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.old,a.new,a.lane)))

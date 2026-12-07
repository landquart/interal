#!/usr/bin/env python3
"""Independent all-table validation for scoped English historical rank exclusions."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from apply_english_exact_historical_comparisons import BASE,HOLDS,RANK,RANKS,TABLE
from reconcile_national_formation import canon,digest,require

def audit(old,new,lane):
    require(digest(old)==BASE[lane],'base SHA drift')
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={a:b for a,b in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        post={a:b for a,b in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(post.keys()-defs.keys()=={TABLE,RANK,HOLDS} and all(post[a]==b for a,b in defs.items()),'unplanned schema drift')
        mods={(t,m):json.loads(p) for t,m,p in db.execute('select * from '+RANK)}
        require(len(mods)==4 and {v['word'] for v in mods.values()}=={'locomotion','heliostat'},'wrong scoped mutation census')
        edited=0;allow=set(RANKS+('stage643_current_recorded_pool',));checked=0
        for (t,) in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; query='select * from {}.'+q
            if t not in allow:
                require(all(a==b for a,b in itertools.zip_longest(db.execute(query.format('old')),db.execute(query.format('main')))),
                        'existing data changed outside exact rank scope: '+t)
                checked+=1
                continue
            order='rank_table,model' if t=='stage643_current_recorded_pool' else 'model'
            for a,b in itertools.zip_longest(db.execute(query.format('old')+' order by '+order),db.execute(query.format('main')+' order by '+order)):
                require(a is not None and b is not None and a[:-1]==b[:-1],'rank set changed unexpectedly')
                k=tuple(a[:-1]) if t=='stage643_current_recorded_pool' else (t,a[0])
                if k not in mods:
                    require(a==b,'unrelated ranking changed');continue
                q=mods[k]; x,y=map(json.loads,(a[-1],b[-1]));z=q['removed_exact_rank_link']
                require(z[1]==q['word']+'\tnoun' and q['untyped_candidates_unmodified'] and q['documentary_counterevidence_preserved'],
                        'typed comparator scope broadened')
                if t=='stage643_current_recorded_pool':
                    for r in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors'):
                        x[r]=[v for v in x[r] if v!=z]
                else:
                    x['open_external_competitors']=[v for v in x['open_external_competitors'] if v!=z[1:3]]
                require(x==y,'winning status or unrelated rank data altered')
                edited+=1
        require(edited==8,'exact proof not mirrored to both ranking ledgers')
        ps=list(db.execute('select * from '+TABLE))
        require(len(ps)==53 and all((z:=json.loads(p))['language']=='en' and z['word']+'\t'+z['pos']==ref and
                    z['dictionary_sense']==sense and z['target_model']==m and not z['membership_admitted'] for m,ref,sense,p in ps),
                'historical source packet escaped comparison scope')
        held=list(db.execute('select * from '+HOLDS))
        require(len(held)==10 and all(not (q:=json.loads(z))['rank_mutation_recommended'] and q['other_readings_remain_open'] for _,_,z in held),'frozen documentary conflicts removed')
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),prior_tables_unchanged=checked,
                changed_rank_payloads=edited,english_exact_documentary_links=len(ps),retained_exact_conflict_scopes=len(held),
                actual_IPM_or_membership_changes=0,global_certifications=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.old,a.new,a.lane)))

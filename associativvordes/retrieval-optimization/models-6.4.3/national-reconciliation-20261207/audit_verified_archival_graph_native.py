#!/usr/bin/env python3
"""Independent no-rank/no-membership verification of indexed proof clusters."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from apply_verified_archival_graph_native import TABLE,BASE
from reconcile_national_formation import canon,digest,require

def audit(old,now,lane):
    require(digest(old)==BASE[lane],'base drift')
    counts=collections.Counter()
    words=set(); preserved=0; proof_total=0
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new.keys()-defs.keys()=={TABLE} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'
            require(all(a==b for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q))),
                    'untouched input table changed: '+t)
            preserved+=1
        for model,ref,s,p in db.execute('select * from '+TABLE):
            v=json.loads(p)
            token,sep,pos=ref.partition('\t'); proof_total+=1
            require(sep and (token,pos)==(v['word'],v['pos']) and not any(v[x] for x in ('frequency_changed','rank_mutated','membership_admitted'))
                    and v['other_readings_remain_open'],'broader scope or ranking change')
            if v.get('lane'):require(v['lane']==lane,'projected evidence leaked across lanes')
            if v['language']=='de':
                z=v['verified_source_loci']
                require(len(z)>=2 and token in z[0]['verified_terms'] and v.get('partial_first_formative')==
                        (token in {'Kernresonanzspektroskopie','Strontiumferrit'}),
                        'invalid modern technical reading or first-formative claim')
            else:
                require(v['sense_id']==s or s.startswith('en-slot:'),'exact English reading drift')
            counts[v['language']+':'+v['classification']]+=1
            words.add((v['language'],v['word'],v['pos']))
    require(proof_total==json.loads(now.with_suffix('.json').read_bytes())['proof_rows'],'unexpected exact documentary comparison count')
    return dict(lane=lane,proof_rows=proof_total,distinct_word_pos_scope_count=len(words),counts=dict(counts),
                input_sha256=digest(old),output_sha256=digest(now),prior_tables_unchanged=preserved,
                no_frequency_rank_membership_change=True,global_claims=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    p.add_argument('lane',choices=tuple(BASE));a=p.parse_args()
    print(canon(audit(a.old,a.now,a.lane)))

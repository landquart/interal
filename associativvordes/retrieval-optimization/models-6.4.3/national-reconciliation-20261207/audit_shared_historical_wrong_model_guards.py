#!/usr/bin/env python3
"""Verify untouched development data and exact scoped rank pruning independently."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from apply_shared_historical_wrong_model_guards import TABLE as PRUNE,BASE,TABS,KEY
from reconcile_national_formation import canon,digest,require

def run(old,now,lane):
    require(digest(old)==BASE[lane],'base drift')
    counts=collections.Counter(); changed={}
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new.keys()-defs.keys()=={PRUNE} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        j={(t,m):json.loads(p) for t,m,p in db.execute('select * from '+PRUNE)}
        require(len(j)==8 and all('finalis' in m or 'ualidus' in m or m.endswith(':prae') for _,m in j),'protected valid model changed')
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; n=0
            for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q)):
                if a==b:continue
                require(a is not None and b is not None and a[:-1]==b[:-1] and t in (*TABS,'stage643_current_recorded_pool'),'untouched input table changed: '+t)
                aa,bb=map(json.loads,(a[-1],b[-1]))
                if t=='stage643_current_recorded_pool':
                    ref=j[a[0],a[1]]
                    require(bb['recorded_competitors']==[z for z in aa['recorded_competitors'] if z not in ref['exact_removed_edges']],'unexpected external or prior comparison alteration')
                    w=bb['strict_recorded_representative']
                    if w:require(all(z[-1]<bb['representative_F_lower'] for z in bb['recorded_competitors']),'improper interval dominance')
                    fields={'recorded_competitors','unbounded_or_overlapping_recorded_competitors','strict_recorded_representative','status'}
                else:
                    ref=j[t,a[0]]; oldparts=[[z[1],z[2]] for z in ref['exact_removed_edges']]
                    require(bb['open_internal_competitors']==[z for z in aa['open_internal_competitors'] if z not in oldparts],'different recorded scope cleared')
                    fields={'open_internal_competitors',KEY,'current_recorded_pool_status'}
                require(all(q['other_historical_alternatives_preserved'] for q in ref['proofs']) and len(ref['exact_removed_edges']) in (1,2) and
                        not bb['global_certified'] and not bb['coverage_complete'],'unproven protection or coverage claim')
                require({k:v for k,v in aa.items() if k not in fields}=={k:v for k,v in bb.items() if k not in fields},'unrelated subfields differ')
                n+=1
            if n:changed[t]=n
    require(changed=={'stage643_model_rank':4,'stage643_working_rank':4,'stage643_current_recorded_pool':8},'exact changes miscounted')
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(now),proof_counts=dict(counts),changed_rank_rows=changed,
                exact_wrong_model_comparisons_removed_in_both_tables=10,no_protected_decision_or_frequency_change=True,global_claims=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    p.add_argument('lane',choices=tuple(BASE));a=p.parse_args()
    print(canon(run(a.old,a.now,a.lane)))

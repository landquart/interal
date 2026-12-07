#!/usr/bin/env python3
"""Independent all-table and strict-rank audit for the V11 exact comparisons."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from reconcile_national_formation import canon, digest, require

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
LOG='stage643_v11_exact_scope_rank_pruning'
def audit(old,now):
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(set(new)-set(defs)=={LOG} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        removed={}
        for t,m,s,p in db.execute('select * from '+LOG):
            removed.setdefault((t,m),[]).append(json.loads(p)['previous_exact_edge'])
        require(sum(map(len,removed.values()))==28,'comparison log incomplete')
        counts={}
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; n=0
            for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q)):
                if a==b:continue
                require(a is not None and b is not None and a[:-1]==b[:-1],'identity or row count drift in '+t)
                require(t in (*TABS,'stage643_current_recorded_pool'),'changed preserved original table '+t)
                before,after=map(json.loads,(a[-1],b[-1]))
                if t=='stage643_current_recorded_pool':
                    edge=removed[a[0],a[1]]
                    require(after['recorded_competitors']==[r for r in before['recorded_competitors'] if r not in edge],'wrong pool deletion')
                    w=after['strict_recorded_representative']
                    if w:
                        require(w==after['documented_representative'] and all(after['representative_F_lower']>v[-1] for v in after['recorded_competitors']),
                                'new leader is not strict against every recorded competitor')
                    fields={'recorded_competitors','unbounded_or_overlapping_recorded_competitors','strict_recorded_representative','status'}
                else:
                    fields={KEY,'current_recorded_pool_status'}
                    targets={}
                    for typ,scope,u,_ in removed[t,a[0]]:
                        f='open_internal_competitors' if typ=='internal' else 'open_prior_competitors'
                        targets.setdefault(f,[]).append([scope,u] if typ=='internal' else ['archive_open',scope,u])
                    for f,exact in targets.items():
                        require(after[f]==[q for q in before[f] if q not in exact],'wrong rank scope deletion')
                        fields.add(f)
                require({k:v for k,v in before.items() if k not in fields}=={k:v for k,v in after.items() if k not in fields},'unrelated subfields differ')
                n+=1
            if n:counts[t]=n
        require(not db.execute('pragma foreign_key_check').fetchall(),'foreign keys changed')
    return dict(preserved_tables=len([n for n,s in defs.items() if s and s.startswith('CREATE TABLE') and n not in counts]),
                changed_rows=counts,membership_and_frequency_unchanged=True,global_claims=0,
                input_sha256=digest(old),output_sha256=digest(now))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path);p.add_argument('now',type=Path);a=p.parse_args()
    print(canon(audit(a.old,a.now)))

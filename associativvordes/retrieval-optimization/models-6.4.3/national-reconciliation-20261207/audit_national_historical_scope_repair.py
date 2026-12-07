#!/usr/bin/env python3
"""Independent all-table and exact rank-scope preservation audit."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from apply_national_historical_scope_repair import BASE,MODEL,PRUNE,RANKS,SCOPE,TABLE
from reconcile_national_formation import canon,digest,require

def audit(old,new,lane):
    require(digest(old)==BASE[lane],'base SHA drift')
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={a:b for a,b in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        post={a:b for a,b in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(post.keys()-defs.keys()=={TABLE,PRUNE} and all(post[a]==b for a,b in defs.items()),'unplanned schema drift')
        checked=0; changed={}; accepted=0
        allow=set(RANKS+('stage643_current_recorded_pool',)) if lane=='cond' else set()
        for (t,) in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; query='select * from {}.'+q
            if t not in allow:
                require(all(a==b for a,b in itertools.zip_longest(db.execute(query.format('old')),db.execute(query.format('main')))),
                        'existing data changed outside exact cond model: '+t)
                checked+=1
                continue
            require(all(a==b for a,b in itertools.zip_longest(db.execute(query.format('old')+' where model<>?',(MODEL,)),
                                                            db.execute(query.format('main')+' where model<>?',(MODEL,)))),
                    'unrelated model edited')
            aa=[x[-1] for x in db.execute(query.format('old')+' where model=? order by 1,2',(MODEL,))]
            bb=[x[-1] for x in db.execute(query.format('main')+' where model=? order by 1,2',(MODEL,))]
            require(len(aa)==len(bb)==(2 if t=='stage643_current_recorded_pool' else 1),'unexpected consolidated rank projection size')
            for a,b in zip(aa,bb,strict=True):
                x,y=json.loads(a),json.loads(b); n=10.52892061076242
                key='recorded_competitors' if t=='stage643_current_recorded_pool' else 'open_prior_competitors'
                oldrole=['prior:archive_open',SCOPE,n,n] if t=='stage643_current_recorded_pool' else ['archive_open',SCOPE,n]
                require(x[key].count(oldrole)==1 and oldrole not in y[key],'archived wrong role not removed exactly')
                x[key]=[r for r in x[key] if r!=oldrole]
                require(x==y,'winning status or unrelated rank data changed')
                changed[t]=changed.get(t,0)+1
        for model,ref,s,p in db.execute('select * from '+TABLE):
            v=json.loads(p); accepted+=1
            require((v['target_model'],v['word']+'\t'+v['pos'],v['dictionary_sense'])==(model,ref,s)
                    and not v['membership_admitted'] and not v['frequency_changed'] and v['other_readings_remain_open'],
                    'model evidence exceeded membership or frequency scope')
        pr=db.execute('select rank_table,model,scope from '+PRUNE+' order by rank_table').fetchall()
        require(accepted==13 and pr==([(t,MODEL,SCOPE) for t in RANKS] if lane=='cond' else []),'evidence/pruning census off')
    return dict(lane=lane,proof_rows=accepted,prior_tables_unchanged=checked,exact_rank_scope_change=changed,
                actual_ipm_or_membership_changes=0,added_global_certifications=0,
                input_sha256=digest(old),output_sha256=digest(new))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.old,a.new,a.lane)))

#!/usr/bin/env python3
"""Independent rank and untouched-table audit for cross-domain exact proof."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from apply_exact_cross_domain_homonym_guard import BASE,DOC,KEY,M,RANK,RANKS
from reconcile_national_formation import canon,digest,require

def audit(old,new,lane):
    require(digest(old)==BASE[lane],'base SHA drift')
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={a:b for a,b in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        post={a:b for a,b in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(post.keys()-defs.keys()=={DOC,RANK} and all(post[a]==b for a,b in defs.items()),'unplanned schema drift')
        edited=0;allow=set(RANKS+('stage643_current_recorded_pool',));checked=0
        target='et11:lexeme:1921';sel='Paleoarchean\tadj'
        state='unique_in_documented_and_current_recorded_pool'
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
                if k[1]!=M:
                    require(a==b,'unrelated ranking changed');continue
                x,y=map(json.loads,(a[-1],b[-1]))
                if t=='stage643_current_recorded_pool':
                    for r in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors'):
                        require(len(x[r])==1 and x[r][0][:2]==['external',sel],'old exact solitary target absent')
                        x[r]=[]
                    x['strict_recorded_representative']=target;x['status']=state
                else:
                    require(x['open_external_competitors']==[[sel,100]],'unexpected remaining comparison or different POS')
                    x['open_external_competitors']=[];x[KEY]=target;x['current_recorded_pool_status']=state
                require(x==y and not y['global_certified'] and not y['coverage_complete'],'other comparison, coverage or certification changed')
                edited+=1
        require(edited==4,'exact removal not reflected in both ranking pairs')
        ps=list(db.execute('select * from '+DOC))
        require(len(ps)==(21 if lane=='less' else 16),'scoped evidence count incorrect')
        for m,ref,r,p in ps:
            v=json.loads(p)
            require(ref==v['word']+'\t'+v['pos'] and not v['membership_admitted'] and not v['frequency_changed'] and
                    v['other_readings_remain_open'] and not v['rank_mutated'],'exact documentary hold scope broadened')
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),prior_tables_unchanged=checked,
                changed_rank_payloads=edited,exact_documentary_links=len(ps),qualified_recorded_leader=target,
                actual_IPM_or_membership_changes=0,global_certifications=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.old,a.new,a.lane)))

#!/usr/bin/env python3
"""Independent all-table audit of national archival competitor preservation."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from apply_exact_national_archive_roles import BASE,M,RANKS,TABLE
from reconcile_national_formation import canon,digest,require

def audit(old,new,lane):
    require(digest(old)==BASE[lane],'base SHA drift')
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={a:b for a,b in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        post={a:b for a,b in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(post.keys()-defs.keys()=={TABLE} and all(post[a]==b for a,b in defs.items()),'unplanned schema drift')
        checked=0; changed={}
        allow=set(RANKS+('stage643_current_recorded_pool',)) if lane=='cond' else set()
        for (t,) in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'
            query='select * from {}.'+q
            if t not in allow:
                require(all(a==b for a,b in itertools.zip_longest(db.execute(query.format('old')),db.execute(query.format('main')))),
                        'existing data changed outside exact cond model: '+t)
                checked+=1
                continue
            require(all(a==b for a,b in itertools.zip_longest(db.execute(query.format('old')+' where model<>?',(M,)),
                                                            db.execute(query.format('main')+' where model<>?',(M,)))),
                    'unrelated model edited')
            aa=[x[-1] for x in db.execute(query.format('old')+' where model=? order by 1,2',(M,))]
            bb=[x[-1] for x in db.execute(query.format('main')+' where model=? order by 1,2',(M,))]
            require(len(aa)==len(bb)==(2 if t=='stage643_current_recorded_pool' else 1),'unexpected consolidated rank projection size')
            for a,b in zip(aa,bb,strict=True):
                x,y=json.loads(a),json.loads(b); n=33.67291031813204; old_u=66.68601101131524; scope='et11:membership:13087'
                first=3 if t=='stage643_current_recorded_pool' else 2
                keys=('recorded_competitors','unbounded_or_overlapping_recorded_competitors') if first==3 else ('open_prior_competitors',)
                for k in keys:
                    idx=[i for i,z in enumerate(x[k]) if z[1]==scope and z[first]==old_u and z[0].endswith('archive_open')]
                    require(len(idx)==1,'archived role absent or duplicated')
                    require(y[k][idx[0]][first]==n,'computed conditional upper not applied')
                    x[k][idx[0]][first]=n
                require(x==y,'unrelated ranking data changed')
                changed[t]=changed.get(t,0)+1
        exact={}
        proof_rows=0
        for model,ref,s,p in db.execute('select * from '+TABLE):
            v=json.loads(p); proof_rows+=1
            require(not v['membership_admitted'] and not v['frequency_changed'] and v['other_readings_remain_open'],
                    'model evidence exceeded membership or frequency scope')
            if ref.startswith('et11:membership:'):
                require(model==M and v['sense_id']==s and v['scope']==ref and v['numeric_comparison_still_open'] and
                        v['independent_admission_required'],'exact archive role not safeguarded')
                require(v['conditional_lemma_cap_proof_sha256'] is not None if lane=='cond' and ref.endswith(':13087')
                        else v['conditional_lemma_cap_proof_sha256'] is None,'conditional proof leaked across lanes')
                exact[v['word']]=v['F']
            else:
                require(ref==v['word']+'\t'+v['pos'] and s==v['dictionary_sense'],'invalid exact native reading')
        require(set(exact)=={'carnivorous','carnivorousness'} and
                proof_rows==(48 if lane=='less' else 40),'inconsistent documentary row count')
    return dict(lane=lane,proof_rows=proof_rows,exact_archival_competitors=exact,prior_tables_unchanged=checked,
                changed_rank_bounds=changed,actual_ipm_or_membership_changes=0,added_global_certifications=0,
                input_sha256=digest(old),output_sha256=digest(new))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.old,a.new,a.lane)))

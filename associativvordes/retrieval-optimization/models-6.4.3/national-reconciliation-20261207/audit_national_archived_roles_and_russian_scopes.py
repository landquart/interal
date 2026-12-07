#!/usr/bin/env python3
"""Independent all-table and exact rank replay validation."""
import argparse,collections,itertools,json,sqlite3
from pathlib import Path
from apply_national_archived_roles_and_russian_scopes import BASE,KEY,RANK,RANKS,TABLE,TRUE,TAKT
from reconcile_national_formation import canon,digest,require

def audit(old,new,lane):
    require(digest(old)==BASE[lane],'base SHA drift')
    changes=collections.Counter()
    with sqlite3.connect(new.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={a:b for a,b in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        post={a:b for a,b in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(post.keys()-defs.keys()=={TABLE,RANK} and all(post[a]==b for a,b in defs.items()),'unplanned schema drift')
        mods={(t,m):json.loads(p) for t,m,p in db.execute('select * from '+RANK)}
        require(len(mods)==12,'unexpected exact rank change census')
        edited={}
        allow=set(RANKS+('stage643_current_recorded_pool',))
        checked=0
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
                q=mods[k]; x,y=map(json.loads,(a[-1],b[-1]))
                if t=='stage643_current_recorded_pool':
                    comp=y['recorded_competitors']; orig=x['recorded_competitors']
                    if q['action'].startswith('exact_wrong'):
                        require(orig.count(q['exact_old_pool_row'])==1 and comp==[v for v in orig if v!=q['exact_old_pool_row']],
                                'extra rank roles removed')
                    else:
                        require(k[1]==TRUE and not orig and comp==[q['new_pool_candidate']] and comp[0][1]==TAKT,'unsafe new rank role')
                    floor=y['representative_F_lower'];over=[v for v in comp if floor is None or v[3]>=floor]
                    require(over==y['unbounded_or_overlapping_recorded_competitors'] and len(over)==q['after_open_count']
                            and len(comp)==q['after_pool_count'],'recomputed overlapping pool mismatch')
                    retained={f:v for f,v in x.items() if f not in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors','strict_recorded_representative','status')}
                    require(all(y[f]==v for f,v in retained.items()),'unchanged rank-pool field mutated')
                    edited[k]=y
                else:
                    change='exact_old_rank_row' if q['action'].startswith('exact_wrong') else 'new_rank_candidate'
                    oldlist=x['open_prior_competitors']
                    want=[v for v in oldlist if v!=q[change]] if change=='exact_old_rank_row' else oldlist+[q[change]]
                    require(y['open_prior_competitors']==want and x[KEY]==q['prior_leader'] and y[KEY]==q['new_leader']
                            and y['current_recorded_pool_status']==q['new_recorded_status'],'rank replay candidate mismatch')
                    retained={f:v for f,v in x.items() if f not in ('open_prior_competitors',KEY,'current_recorded_pool_status')}
                    require(all(y[f]==v for f,v in retained.items()),'unrelated ranking field changed')
                if t=='stage643_model_rank' and q['prior_leader']!=q['new_leader']:
                    changes['added_within_recorded' if q['new_leader'] else 'withdrawn_within_recorded']+=1
        require(changes=={'added_within_recorded':2,'withdrawn_within_recorded':1},'leader coverage result is wrong')
        for (t,m),p in edited.items():
            r=json.loads(db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0])
            require(p['strict_recorded_representative']==r[KEY] and p['status']==r['current_recorded_pool_status']
                    and not p['coverage_complete'] and not p['global_certified'] and not r['global_certified']
                    and (not p['strict_recorded_representative'] or all(z[3]<p['representative_F_lower'] for z in p['recorded_competitors'])),
                    'cross-table status or strict inequality failed')
        ru=[json.loads(p) for (p,) in db.execute('select payload from '+TABLE)]
        require(len(ru)==16 and len({r['word'] for r in ru})==10 and all(r['language']=='ru' and r['lane']==lane and
                not r['membership_admitted'] and not r['frequency_changed'] and r['other_readings_remain_open'] for r in ru),
                'Russian typed scope or evidence count invalid')
        blocked=[r for r in ru if r['word']=='фактить']
        require(blocked and all('does_not_prove_exact_factum_nominalization_selector' in r['classification'] for r in blocked),
                'inexact Russian formative was falsely confirmed')
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(new),prior_tables_unchanged=checked,
                changed_rank_rows=len(mods),confirmed_recorded_pool_changes=dict(changes),russian_exact_documentary_links=len(ru),
                actual_IPM_or_membership_changes=0,global_certifications=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(audit(a.old,a.new,a.lane)))

#!/usr/bin/env python3
"""Independent all-table and invariant audit for the small Russian IPM update."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from reconcile_national_formation import canon, digest, require
from apply_ru_importer_frequency_upper import INPUT, PROOFS, TABS, TABLE, KEY

IDS={9316,9317,3394,9322,9323,3395}
SCOPES={'et11:membership:'+str(i) for i in (3395,9322,9323)}
LEX={'et11:lexeme:'+str(i) for i in (3395,9322,9323)}
MODELS={m for _,m,_ in PROOFS.values()}
EXPECTED={'ipm_lexeme':3,'ipm_lexeme_source':6,'binding':3,'stage643_membership_ipm':6,
          'stage643_frequency_replay':3,'stage643_model_rank':3,'stage643_working_rank':3,'stage643_current_recorded_pool':6}
def audit(old,now):
    require(digest(old)==INPUT,'source checkpoint mismatch')
    preserved=[];counts={}
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new.keys()-defs.keys()=={TABLE} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; n=0
            x=db.execute('select * from old.'+q); y=db.execute('select * from main.'+q)
            for a,b in itertools.zip_longest(x,y):
                if a==b:continue
                require(a is not None and b is not None and t in EXPECTED,'lexical or protected relation modified')
                n+=1
                if t=='ipm_lexeme':
                    require(a[0] in LEX and a[:4]==b[:4] and b[3]<=b[4]<a[4],'lexeme cap not conservative')
                elif t=='ipm_lexeme_source':
                    require(a[0] in LEX and a[:5]==b[:5] and a[6:8]==b[6:8] and a[6] is None and b[5]>=a[4] and a[5] is None,'unapproved point or scope in source observations')
                    oldp,newp=map(json.loads,(a[-1],b[-1]))
                    require(newp['proofs'][:-1]==oldp['proofs'] and not newp['proofs'][-1]['sense_IPM_certified'],'existing source evidence modified')
                elif t=='stage643_membership_ipm':
                    require(a[0] in SCOPES and a[:4]==b[:4] and a[5:7]==b[5:7] and a[5] is None,'source membership finding changed rather than cap')
                elif t=='binding':
                    require(a[0] in SCOPES and a[:3]==b[:3] and a[4]==b[4] and b[2]<=b[3]<a[3],'binding or lower changed')
                elif t=='stage643_frequency_replay':
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[0]==b[0] and a[0] in LEX and aa['F'][0]==bb['F'][0]<bb['F'][1]<aa['F'][1],'not a narrower replay interval')
                elif t in TABS:
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[0]==b[0] and a[0] in MODELS and not bb['global_certified'] and not bb['coverage_complete'],'rank or certification changed outside scope')
                    require(all(aa[k]==bb[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')),'other competition dropped')
                    floor=max(x['F'][0] for x in bb['documented_candidates'])
                    pos=sorted(x['lexeme'] for x in bb['documented_candidates'] if x['F'][1]>=floor)
                    require(pos==bb['possible_documented_representatives'] and
                            bb['documented_representative']==(pos[0] if len(pos)==1 else None),'invalid strict interval dominance')
                    for ca,cb in zip(aa['documented_candidates'],bb['documented_candidates'],strict=True):
                        if cb['lexeme'] not in LEX:require(ca==cb,'independent incumbent changed')
                else:
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[:2]==b[:2] and a[1] in MODELS and aa['recorded_competitors']==bb['recorded_competitors']
                            and not bb['global_certified'] and not bb['coverage_complete'],'recorded competitor corpus or certification changed')
                    win=bb['strict_recorded_representative']
                    if win:
                        require(all(bb['representative_F_lower']>v[-1] for v in bb['recorded_competitors']),'not strictly above recorded competitor')
            if n: counts[t]=n
            else:preserved.append(t)
        require(counts==EXPECTED,'unexpected edit counts')
        require({s for s, in db.execute('select scope from '+TABLE)}==SCOPES,'journal scope incomplete')
        r={m:json.loads(p)[KEY] for m,p in db.execute('select model,payload from stage643_model_rank') if m in MODELS}
        require({x for x in r.values() if x}=={'et11:lexeme:9316','et11:lexeme:3394'},'wrong recorded winners')
    return dict(input_sha256=digest(old),output_sha256=digest(now),table_changes=counts,original_tables_unchanged=sorted(preserved),
                exact_rank_results=r,source_point_changes=0,production_changed=False,global_certified=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    a=p.parse_args();print(canon(audit(a.old,a.now)))

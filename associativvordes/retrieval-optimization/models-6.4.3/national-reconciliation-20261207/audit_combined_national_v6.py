#!/usr/bin/env python3
"""Independent full table and ranking audit of the reproducible combined snapshot."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from reconcile_national_formation import canon, digest, require

SUSP='et11:membership:1127'; SUSP_MODEL='stage643:model:fac:en:latin-pivot:facticius'
TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def diff(db,t,where='',args=()):
    q='"'+t+'"'
    a=db.execute('select * from prior.'+q+where,args)
    b=db.execute('select * from main.'+q+where,args)
    return [(x,y) for x,y in itertools.zip_longest(a,b) if x!=y]
def audit(old, current, expected):
    require(digest(current)==expected['output_sha256'],'live bytes differ from repeated release')
    with sqlite3.connect(current.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as prior',(old.resolve().as_uri()+'?mode=ro',))
        frozen=[]; changed={}
        schemas=list(db.execute("select name,sql from prior.sqlite_schema where name not like 'sqlite_%'"))
        for k,sql in schemas:
            require(db.execute('select sql from main.sqlite_schema where name=?',(k,)).fetchone()==(sql,),
                    'schema drift in '+k)
        for t, in db.execute("select name from prior.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            lookup={'suspended_experimental_binding':('scope',SUSP),'binding':('membership_id',SUSP),
                    'model':('id',SUSP_MODEL),'residual':('id',SUSP)}
            if t in lookup:
                key,v=lookup[t]
                require(not diff(db,t,' where '+key+' != ?',(v,)),'nonexact model/binding change in '+t)
                changed[t]=1
            elif t in TABS or t=='stage643_current_recorded_pool':
                d=diff(db,t)
                for x,y in d:
                    require(x and y and x[:-1]==y[:-1],'rank/model identity drift')
                    src,new=map(json.loads,(x[-1],y[-1]))
                    require(not new.get('global_certified') and not new.get('coverage_complete'),'unsupported certified scope')
                    winner=new.get('strict_recorded_representative') or new.get(KEY)
                    if winner and t=='stage643_current_recorded_pool':
                        require(winner==new['documented_representative'] and all(new['representative_F_lower']>v[-1] for v in new['recorded_competitors']),
                                'winner is not strictly above every recorded candidate')
                    allowed=({SUSP_MODEL} |
                        {m for m, in db.execute('select distinct model from stage643_exact_prior_rank_exclusion')} |
                        {x['model'] for x in expected['exact_archive_pruning']})
                    require(new['model'] in allowed,'out of scope rank row')
                    if new['model']!=SUSP_MODEL:
                        require(src['documented_representative']==new['documented_representative'] and src['possible_documented_representatives']==new['possible_documented_representatives'],'incumbent or original documented candidates changed')
                changed[t]=len(d)
            else:
                require(not diff(db,t),'unaltered original table '+t+' differs')
                frozen.append(t)
        require(not db.execute('pragma foreign_key_check').fetchall(),'binding referential failure')
        require(db.execute('select count(*) from membership').fetchone()==(8200,),'membership or provenance lost')
        require(db.execute('select count(*) from binding').fetchone()==(8188,),'exactly one binding should be suspended')
        require(db.execute('select count(*) from ipm_lexeme_source').fetchone()==(56650,),'original frequency pairs differ')
        inherited={'43bdb56604b36185bb8110b3e8d3db1736662bf8d992bc2ad3a282f712dba90c':160,
                   'b09cc05143babb4f4de5a2d8e6f63edf4164c6078c0a11e36cbc719308e7603e':108}
        evidence_n=sum(sum(v.values()) for v in expected['links'].values())+inherited[expected['input_sha256']]
        require(db.execute('select count(*) from stage643_national_competitor_evidence').fetchone()==(evidence_n,),
                'evidence packet coverage differs')
        return dict(previous_sha256=digest(old),combined_release_sha256=digest(current),unchanged_original_tables=len(frozen),
                    scoped_changes=changed,full_original_records_compared=True,global_claims=0,normative_changes=0)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('previous',type=Path);p.add_argument('current',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
    print(canon(audit(a.previous,a.current,json.loads(a.receipt.read_text()))))

#!/usr/bin/env python3
"""Use already audited exact roots to retire demonstrably mismatched internal candidates."""
import argparse, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
BASE={'less':'afb145495c72d4595cd89427b565ddaca6de8067b7203fa04da9e06eb6ef444c',
      'cond':'26af09c9111cee1eaae7b24638f80b232cc02c0c7d38a86112c42682d3ffb1ec'}
# Exact boundary: do not infer "any absent path is wrong"; only the listed
# established mismatches to documented substantive branches qualify.
PLANS={
 10137:('de','salin','same adjectival -in formation',{'salame','salarius','in'}),
 12425:('en','very','Exact adjective historical model documented',{'verdit','ueritas','veridicus','verifico'}),
 13095:('en','carnitine','chemical naming suffix as the first',{'carnelevare','carnalis','carnaticum','carnivorus','in'}),
 13105:('de','Carnitin','chemical naming suffix as the first',{'carnelevare','carnivorus','in'}),
 13160:('ru','карнитин','chemical naming suffix as the first',{'carnelevare','carnivorus','in'}),
 5682:('de','Judikative','same adjectival suffix -ativ/-ativus',{'prae'}),
 828:('en','sensory','same lexical noun pivot',{'ad','con','dis','re','sententia','sentiens-lexicalized-adjective'}),
}
def review_table(db):
    expected={}
    for n,(l,word,phrase,remove_tails) in PLANS.items():
        scope=f'et11:membership:{n}'
        p=db.execute('select status,payload from direct_model_review where scope=?',(scope,)).fetchone()
        r=json.loads(p[1]);require(p[0]=='protected_model_documented' and r['protected'] and
           (r['scope'],r['word'],r['language'])==(scope,word,l) and phrase in r['reason']
           and len(r['model_choices'])==1 and not r.get('retained_model_choices') and r.get('source_evidence'),
           'pinned exact morphology review differs')
        require(not db.execute('select 1 from binding where membership_id=?',(scope,)).fetchone(),'scope active')
        expected[scope]=(r,remove_tails)
    return expected

def plans(db):
    expected=review_table(db)
    out={}
    for t in TABS:
        for model,r0,p0 in db.execute(f"""select a.model,a.payload,b.payload from {t} a
            join stage643_current_recorded_pool b on b.model=a.model and b.rank_table=?
            where json_extract(a.payload,'$.language') in ('en','de','ru') order by a.model""",(t,)):
            r,p=json.loads(r0),json.loads(p0)
            tail=model.rsplit(':',1)[-1]
            remove={}
            for scope,high in r.get('open_internal_competitors',[]):
                if scope not in expected:continue
                doc,tails=expected[scope]
                require((doc['family'],doc['language'])==(r['family'],r['language']),'protected candidate family/sense drift')
                if tail not in tails: continue
                require(model not in doc['model_choices'],'would remove documented model')
                k=[x for x in p['recorded_competitors'] if x[:3]==['internal',scope,high]]
                require(len(k)==1,'exact pool scope not present')
                remove[scope]=k[0]
            if not remove:continue
            pp=[x for x in p['recorded_competitors'] if x not in remove.values()]
            w=r['documented_representative'];pvs=r['possible_documented_representatives']
            floor=next((x['F'][0] for x in r['documented_candidates'] if x['lexeme']==w),
                       max((x['F'][0] for x in r['documented_candidates']),default=0))
            holds=[k for k in pp if k[-1]>=floor]
            status=('no_confirmed_candidate' if not pvs else 'documented_intervals_overlap' if not w else
                    'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else
                    'recorded_competitor_not_strictly_bounded' if holds else
                    'unique_in_documented_and_current_recorded_pool')
            win=w if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not r[KEY] or r[KEY]==win,'strict lead must not regress')
            newp=p|{'recorded_competitors':pp,'unbounded_or_overlapping_recorded_competitors':holds,
                    'strict_recorded_representative':win,'status':status}
            newr=r|{'open_internal_competitors':[x for x in r['open_internal_competitors'] if x[0] not in remove],
                    KEY:win,'current_recorded_pool_status':status}
            require(not newp['global_certified'] and not newp['coverage_complete'],'invented global coverage')
            out[t,model]=(newr,newp,remove,p['status'])
    return expected,out

def run(input,output,lane,receipt):
    require(digest(input)==BASE[lane] and not output.exists(),'frozen V8 input')
    output.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(input.resolve().as_uri()+'?mode=ro',uri=True) as db:
        expected, delta=plans(db)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'
        shutil.copyfile(input,dst)
        with sqlite3.connect(dst) as c:
            c.execute('begin immediate')
            c.execute('create table stage643_v9_internal_documented_rank_pruning(rank_table text,model text,scope text,payload text not null,primary key(rank_table,model,scope)) without rowid')
            for (t,m),(r,p,rm,old) in delta.items():
                c.execute(f'update {t} set payload=? where model=?',(canon(r),m))
                c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(p),t,m))
                for scope,b in sorted(rm.items()):
                    c.execute('insert into stage643_v9_internal_documented_rank_pruning values(?,?,?,?)',
                              (t,m,scope,canon(dict(old_edge=b,prior_exact_review=expected[scope][0],
                                                   protection_unchanged=True,previous_status=old,new_status=p['status']))))
            c.commit()
            require(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,output)
    ret=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(output),
             rank_model_rows=len(delta),retired_model_counterpart_edges=sum(len(v[2]) for k,v in delta.items() if k[0]==TABS[0]),
             protected_reviews_reused=len(expected),new_scope_limited_winners=[
                dict(rank=t,model=m,lexeme=p['strict_recorded_representative'])
                for (t,m),(r,p,rm,old) in delta.items() if p['strict_recorded_representative'] and p['status']!=old],
             memberships_or_frequencies_changed=0,all_global_claims_remain_false=True)
    receipt.write_text(canon(ret)+'\n');print(canon(ret))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=BASE,required=True);a=p.parse_args();l=a.lane
    run(a.root/'national/live-v8'/f'{l}.sqlite',a.out/f'{l}.sqlite',l,a.out/f'{l}.json')

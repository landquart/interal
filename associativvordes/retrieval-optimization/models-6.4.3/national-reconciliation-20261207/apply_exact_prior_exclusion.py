#!/usr/bin/env python3
"""Replay an already recorded exact exclusion in rank sidecars only."""
import argparse, hashlib, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
SCOPE='et11:membership:822'
FAMILY='et11:family:sent'
def derive(db):
    review=db.execute('select status,payload from direct_model_review where scope=?',(SCOPE,)).fetchone()
    require(review and review[0]=='protected_prior_decision_retained','exact negative review missing')
    r=json.loads(review[1])
    require((r['word'],r['sense'],r['family'],r['language'],r['protected'])==('scent','et11:sense:822',FAMILY,'en',True)
            and any(s['classification']=='prior_archive_exclusion_not_reopened' for s in r['source_evidence']),
            'exact negative review boundary drift')
    # Do not infer EN scope from the separate French tendon owner decision.
    require(not db.execute("select 1 from membership where id=? or json_extract(payload,'$.archive_membership_id')=?",(SCOPE,SCOPE)).fetchone(),
            'the archived exclusion maps to an active member')
    out={}
    for tab in TABS:
        for model,p,pool in db.execute(f"""select a.model,a.payload,b.payload from {tab} a
            join stage643_current_recorded_pool b on a.model=b.model and b.rank_table=?
            where json_extract(a.payload,'$.family')=? and json_extract(a.payload,'$.language')='en'
            order by a.model""",(tab,FAMILY)):
            q=json.loads(p); s=json.loads(pool)
            old=[x for x in q['open_internal_competitors'] if x[0]==SCOPE]
            prior=[x for x in s['recorded_competitors'] if x[0]=='internal' and x[1]==SCOPE]
            require(len(old)==len(prior)<=1,'archive scope rank inconsistency '+model)
            if not old: continue
            require(prior[0][2]==old[0][1],'former scope bound drift '+model)
            candidate_winner=q['documented_representative']
            possible=q['possible_documented_representatives']
            require(s['possible_documented_representatives']==possible and s['documented_representative']==candidate_winner,
                    'documented ranking mismatch '+model)
            floor=next((x['F'][0] for x in q['documented_candidates'] if x['lexeme']==candidate_winner),
                       max((x['F'][0] for x in q['documented_candidates']), default=0))
            require(not candidate_winner or floor==s['representative_F_lower'],'incumbent floor drift '+model)
            retained=[x for x in s['recorded_competitors'] if x not in prior]
            held=[x for x in retained if x[-1]>=floor]
            status=('no_confirmed_candidate' if not possible else 'documented_intervals_overlap' if not candidate_winner
                    else 'coverage_recheck_required' if q['new_or_changed_model_competitor_coverage_requires_recheck']
                    else 'recorded_competitor_not_strictly_bounded' if held
                    else 'unique_in_documented_and_current_recorded_pool')
            win=candidate_winner if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not q[KEY] or q[KEY]==win,'strict representative regressed '+model)
            q2=q|{'open_internal_competitors':[x for x in q['open_internal_competitors'] if x not in old],
                  KEY:win,'current_recorded_pool_status':status}
            pools=s|{'recorded_competitors':retained,'unbounded_or_overlapping_recorded_competitors':held,
                     'status':status,'strict_recorded_representative':win}
            require(q2.get('global_certified') is False and pools.get('global_certified') is False and pools.get('coverage_complete') is False,
                    'do not alter global state')
            out[(tab,model)]=dict(scope=SCOPE,reason='exact preexisting archive exclusion, not a new exclusion',
                                  retained_archival_reviews=True,removed_ranking_edge=prior[0],
                                  input_rank_sha=hashlib.sha256(p.encode()).hexdigest(),
                                  input_pool_sha=hashlib.sha256(pool.encode()).hexdigest(),
                                  previous_status=s['status'],rank=q2,pool=pools)
    require(out,'expected recorded exact-scope rank rows not found')
    return out

def apply_in_transaction(c,rows):
    c.execute('create table stage643_exact_prior_rank_exclusion(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
    for (rank,model),v in rows.items():
        require(rank in TABS,'not a rank table')
        p=c.execute('select payload from '+rank+' where model=?',(model,)).fetchone()
        s=c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(rank,model)).fetchone()
        require(p and s and hashlib.sha256(p[0].encode()).hexdigest()==v['input_rank_sha'] and
                hashlib.sha256(s[0].encode()).hexdigest()==v['input_pool_sha'],'rank predecessor mismatch')
        c.execute('update '+rank+' set payload=? where model=?',(canon(v['rank']),model))
        c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',
                  (canon(v['pool']),rank,model))
        c.execute('insert into stage643_exact_prior_rank_exclusion values(?,?,?)',(rank,model,canon(v)))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('database',type=Path);p.add_argument('receipt',type=Path)
    p.add_argument('--apply',type=Path);a=p.parse_args()
    sha=digest(a.database)
    with sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows=derive(db)
    if a.apply:
        require(not a.apply.exists(),'output exists')
        a.apply.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=a.apply.parent) as tmp:
            dst=Path(tmp)/'index.sqlite'
            shutil.copyfile(a.database,dst)
            with sqlite3.connect(dst) as c:
                c.execute('begin immediate')
                apply_in_transaction(c,rows)
                c.commit()
                require(c.execute('pragma quick_check').fetchall()==[('ok',)],'invalid output')
            require(digest(a.database)==sha,'input changed')
            os.replace(dst,a.apply)
    a.receipt.write_text(canon(dict(input_sha256=sha,output_sha256=digest(a.apply) if a.apply else None,
                            exact_scope=SCOPE,modified_rank_rows=len(rows),frequency_changes=0,membership_changes=0,
                            case_rows=[dict(rank_table=t,model=m,previous_status=x['previous_status'],
                                            new_status=x['pool']['status'],recomputed_representative=x['pool']['strict_recorded_representative'],
                                            removed=x['removed_ranking_edge']) for (t,m),x in rows.items()]))+'\n')
if __name__=='__main__': main()

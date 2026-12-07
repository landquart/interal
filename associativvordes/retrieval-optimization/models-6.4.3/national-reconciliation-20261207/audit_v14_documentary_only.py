#!/usr/bin/env python3
"""Independent all-table proof and protected-route frequency impact report."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from attach_v14_native_dictionary_loci import TABLE, BASE
from reconcile_national_formation import canon, digest, require

def audit(old,now):
    lane=old.stem
    require(digest(old)==BASE[lane],"input drift")
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new.keys()-defs.keys()=={TABLE} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        tables=[]
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'
            require(all(a==b for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q))),'unrelated table modified '+t)
            tables.append(t)
        proofs=list(db.execute('select model,reference,reading,payload from '+TABLE))
        require(len(proofs)==(10 if lane=='less' else 7),'unexpected exact comparison evidence count')
        for m,r,s,p in proofs:
            p=json.loads(p)
            require(p['exact_reference']==r and r.partition('\t')[0]==p['word'] and r.partition('\t')[2] in ('noun','adj','verb') and
                    p['model_scope']==m and s=='typed-locus:'+p['language']+':'+p['word'] and
                    p['other_readings_held'] and not p['rank_changed'] and not p['lexical_identity_joined'],
                    'scope was improperly extended')
            if p['word']=='курсиха':
                require(p['base_proof']['nautical_scope_3317_not_used'] and p['base_proof']['typed_IPM_not_transferred'],
                        'directional meaning or frequency improperly reused')
            if p['word']=='Vakuumfluktuation':
                require(p['base_proof']['model']==m and p['base_proof']['scope'] in
                        ('et11:membership:12307','et11:membership:4353'),'constituent mismatch')
        impact=[]
        for scope,p in db.execute('select id,payload from stage643_national_residual_reconciliation'):
            q=json.loads(p)
            if q['status']!='historical_alternatives_not_resolved':continue
            base=db.execute('select payload from direct_model_review where scope=?',(scope,)).fetchone()
            a=json.loads(base[0])
            require(a['protected'] and a['membership_unchanged'] and a['source_IPM_unchanged'],'protected input drift')
            hypotheses=[]
            for model in a['retained_model_choices']:
                rr=db.execute('select payload from stage643_working_rank where model=?',(model,)).fetchone() if model else None
                if rr:
                    r=json.loads(rr[0]); require((r['family'],r['language'])==(a['family'],a['language']),'rank scope drift')
                    cands=r['documented_candidates']; lo=max((x['F'][0] for x in cands),default=None)
                    calc='strictly_below_existing_documented_F_floor' if lo is not None and a['F'][1]<lo else 'cannot_rule_out_effect_on_representative'
                else:
                    lo=None
                    calc=('no_assignment_under_this_hypothesis' if model is None else 'absent_comparison_model_P_impact_not_measured')
                hypotheses.append(dict(model=model,current_documented_F_floor=lo,candidate_F=a['F'],conditional_impact=calc))
            impact.append(dict(scope=scope,word=a['word'],language=a['language'],correlated_group=a['correlated_group'],original_preference=a['preferred_model'],
                               protected_unchanged=True,admission_not_assumed=True,hypotheses=hypotheses,
                               no_claim_about_top_five_P=True))
    require(len(impact)==7,'protected alternatives coverage mismatch')
    return dict(preserved_tables=sorted(tables),exact_documentary_scope_count=len(proofs),input_sha256=digest(old),
                output_sha256=digest(now),protected_alternatives_frequency_sensitivity=impact,
                top_five_P_not_calculated=True,no_new_admissions_or_scores=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path);a=p.parse_args()
    print(canon(audit(a.old,a.now)))

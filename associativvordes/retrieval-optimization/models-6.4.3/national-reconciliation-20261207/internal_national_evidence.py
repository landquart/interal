#!/usr/bin/env python3
"""Join exact internal queue scopes to already locked decisions, without ranking deletion."""
import argparse, collections, hashlib, json, sqlite3
from pathlib import Path
from integrate_national_competitor_evidence import canonical_model, load
from reconcile_national_formation import canon, digest, require

def resolve(db,queue):
    seen=set()
    out=[]
    for q in queue:
        if q['language'] not in {'en','de','ru'} or q['kind']!='internal': continue
        scope=q['reference']
        require(scope is not None,'internal row lacks exact ID')
        require((scope,q['model']) not in seen,'unexpected duplicate internal edge')
        seen.add((scope,q['model']))
        a=db.execute('select payload from stage643_national_residual_reconciliation where id=?',(scope,)).fetchone()
        require(a is not None,'unreconciled internal row '+scope)
        r=json.loads(a[0])
        require(r['language']==q['language'],'internal language drift')
        rev=r['evidence'].get('direct_model_review',{}).get('record',{})
        if rev:
            require(rev['scope']==scope and rev['family']==q['family'],'preserved reading drift')
        if r['status']=='prior_exclusion_preserved':
            out_status='exact_prior_exclusion_no_reopening'
        elif r['status']=='archive_identity_mismatch_no_active_model':
            out_status='exact_identity_mismatch_no_active_model'
        elif r['status'] in {'documented_same_formation_on_hold','documented_exact_formation_on_hold'}:
            out_status=('documented_same_model_protected' if canonical_model(q['model'])==canonical_model(r['model'])
                        else 'different_from_documented_model_protected')
        elif r['status']=='historical_alternatives_not_resolved':
            alt={canonical_model(k) for k in r['models'] if k is not None}
            # A preferred model is not a decision, and an unmodeled branch
            # prevents strong wrong-model proof for the other candidates.
            out_status=('retained_historical_option' if canonical_model(q['model']) in alt
                        else 'not_current_documented_option_pending_history')
        elif r['status']=='protected_conditional_formation_only':
            out_status='protected_conditional_preference_only'
        elif r['status']=='integrated_exact_owner_alias':
            out_status=('already_bound_same_model_canonical_alias' if canonical_model(q['model'])==canonical_model(r['model'])
                        else 'different_from_exact_owner_binding')
        else:
            raise ValueError('unsupported internal row '+scope)
        out.append(dict(scope=scope,sense=rev.get('sense') or r.get('sense'),word=r['word'],proposed_model=q['model'],
                        family=q['family'],language=q['language'],status=out_status,archive_locked=r['locked'],
                        preferred_only=r.get('preferred'),documented_model=r.get('model'),queue_evidence=q,
                        ranking_touched=False,membership_touched=False))
    return sorted(out,key=lambda r:(r['language'],r['scope'],r['proposed_model']))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('index',type=Path);p.add_argument('queue',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args()
    with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro',uri=True) as db:
        data=resolve(db,list(load(a.queue)))
    raw=''.join(canon(v)+'\n' for v in data)
    a.out.write_text(raw)
    c=collections.Counter((x['language'],x['status']) for x in data)
    a.receipt.write_text(canon(dict(index_sha256=digest(a.index),queue_sha256=digest(a.queue),
                                  output_sha256=digest(a.out),rows=len(data),scopes=len({x['scope'] for x in data}),
                                  counts={l:{state:v for (lang,state),v in sorted(c.items()) if l==lang}
                                          for l in ('en','de','ru')}))+'\n')
if __name__=='__main__': main()

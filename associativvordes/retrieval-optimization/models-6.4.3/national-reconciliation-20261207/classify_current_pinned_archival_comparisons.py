#!/usr/bin/env python3
"""Separate carried archive holds from actual active rank blockers without touching SQLite."""
import argparse,collections,gzip,hashlib,json,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
ARCHIVE='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
def sh(x):return hashlib.sha256(x).hexdigest()
def rows(f):
    with gzip.open(f,'rb') as s:return [(json.loads(line),sh(line.rstrip(b'\n'))) for line in s]
def pack(p,a):
    a=sorted(a,key=canon)
    b=gzip.compress(''.join(canon(x)+'\n' for x in a).encode(),mtime=0)
    p.write_bytes(b[:9]+bytes([255])+b[10:])
    return {'records':len(a),'sha256':digest(p)}
def build(archive,root,out):
    require(digest(archive)==ARCHIVE,'ET11 original archive drift')
    out.mkdir(parents=True,exist_ok=True)
    evidence={}
    sx={s:rows(root/s/(s+'-residual-scope-coverage.jsonl.gz')) for s in ('less','cond')}
    ax={s:rows(root/s/(s+'-archived-set-coverage.jsonl.gz')) for s in ('less','cond')}
    require(sorted(sx['less'],key=canon)==sorted(sx['cond'],key=canon) and len({q['id'] for q,_ in sx['less']})==36,'unmatched original 36 records')
    require(sorted(ax['less'],key=canon)==sorted(ax['cond'],key=canon) and len({q['id'] for q,_ in ax['less']})==23,'unmatched original 23 groups')
    snapshots={};output={}; archived=collections.defaultdict(list); forecasts={}
    for l,a in sx.items():
        t=root/l
        raw=json.loads((t/(l+'-receipt.json')).read_text());snapshots[l]=raw['database_sha256']
        comp=rows(t/(l+'-exact-recorded-competition.jsonl.gz'))
        scoped=[(q,h) for q,h in comp if q['kind'] in {'internal','prior:archive_open'}]
        require(len(set((q['model'],q['rank_ordinal']) for q,h in comp))==len(comp),'duplicate physical rank row')
        byscope={q['id']:(q['payload'],h) for q,h in a}
        groups=collections.defaultdict(list)
        for q,h in ax[l]:
            for sc in q['payload']['statuses']:groups[sc].append((q['id'],h))
        for q,h in scoped:
            sc=q['ref']; r,rh=byscope.get(sc,({},None)); raw_status=r.get('status')
            known=q['next_verified_scope'].startswith('archive_morphology_confirmed_keep_eligibility_and_frequency_work_separate')
            # Strictly separate hypotheses denoted as withheld, exact model roles and unchanged rank rows.
            if raw_status in {'historical_alternatives_not_resolved','archive_identity_mismatch_no_active_model'}:
                state='scoped_morphology_or_identity_unresolved'
            elif raw_status=='protected_conditional_formation_only':state='conditional_working_formation_no_admission'
            elif raw_status in {'documented_same_formation_on_hold','documented_exact_formation_on_hold'}:
                state=('documented_model_still_held' if r.get('model')==q['model'] else 'candidate_model_differs_from_documented_model_do_not_transfer')
            elif raw_status=='prior_exclusion_preserved':state='prior_exclusion_requires_no_new_membership_review'
            elif known: state='confirmed_archive_formation_pending_eligibility_or_frequency'
            else:state='exact_archive_id_pending_original_source_join'
            archived[sc].append(dict(lane=l,model=q['model'],kind=q['kind'],family=q['family'],language=q['language'],
                rank_ordinal=q['rank_ordinal'],exact_rank_row_sha256=h,exact_rank_pool_sha256=q['pool_sha256'],residual_status=raw_status,
                original_residual_sha256=rh,original_groups=[dict(id=k,row_sha256=v) for k,v in sorted(groups[sc])],
                morphologist_disposition=state,documented_model=r.get('model'),historical_alternative_models=r.get('models'),
                typed_frequency_bound=r.get('typed_frequency'),F_lower=q['confirmed_F_floor'],F_upper=q['current_F_upper'],
                can_affect_representative=q['comparator_can_affect_representative'],scope_proof_links=q['proof_links'],no_mutation=True))
        forecasts[l]=collections.Counter()
        for q,h in comp:
            if q['kind']=='external':
                r=q['ref']; cell='typed' if r and '\t' in r else ('untyped' if r else 'anonymous')
                forecasts[l][q['language'],cell,q['next_verified_scope']]+=1
    qscope={q['id']:q['payload'].get('word') for q,_ in sx['less']}
    comp_data=[]
    look=set(archived)
    with zipfile.ZipFile(archive) as z:
        def collect(table,path):
            result={}
            for line in z.open(path):
                q=json.loads(line); id=q.get('id')
                if id in table:result[id]=(q,sh(line.rstrip(b'\n')))
            return result
        om=collect(look,'database/memberships.jsonl')
        os=collect({q.get('sense_id') for q,_ in om.values()},'database/senses.jsonl')
        ol=collect({q.get('lexeme_id') for q,_ in om.values()},'database/lexemes.jsonl')
    for sc,ls in sorted(archived.items()):
        qm,mh=om.get(sc,({},None));qs,sh0=os.get(qm.get('sense_id'),({},None));ql,lh=ol.get(qm.get('lexeme_id'),({},None))
        comp_data.append(dict(scope=sc,exact_archive_membership_sha256=mh,sense=qm.get('sense_id'),exact_archive_sense_sha256=sh0,
                         archive_gloss=qs.get('gloss'),archive_lexeme_id=qm.get('lexeme_id'),archive_word=ql.get('original_spelling') or qscope.get(sc),
                         exact_archive_lexeme_sha256=lh,links=ls,lookup_deduplication_does_not_merge_projections=True))
    output['retained-exact-archival-comparisons.jsonl.gz']=pack(out/'retained-exact-archival-comparisons.jsonl.gz',comp_data)
    holds=collections.Counter()
    for r in comp_data:
        for x in r['links']:holds[x['lane'],x['language'],x['morphologist_disposition']]+=1
    res=dict(v44_databases=snapshots,outputs=output,original_residuals=36,original_groups=23,
             original_residual_status_counts=sorted(collections.Counter((q['payload']['language'],q['payload']['status']) for q,_ in sx['less']).items()),
             archives_covered=len(comp_data),internal_plus_archive_open_counts=sorted(holds.items()),external_rank_rows_separate_per_projection={k:sorted(v.items()) for k,v in forecasts.items()},
             no_rank_or_membership_mutation=True,objective_uncertainty_not_inferred_from_coverage_gaps=True)
    (out/'receipt.json').write_text(canon(res)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('archive','root','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();build(a.archive,a.root,a.out)

#!/usr/bin/env python3
"""Review historical proofs for every residual D337 source pair.
V181 is itself the exact original pre-reconstruction database. The separate
reconstruction utility would create ipm_previous_source_values in its output;
that table must not be required in the original V181.
Do not restore an obsolete source-version bound as a current lexical value.
"""
import argparse,collections as C,gzip,hashlib,json,math
from pathlib import Path
PIN='1707769ad05f735fcf25755335a687b8521196cb2e52c2571c52a85ad8bbe0d6'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def finite(v):return isinstance(v,list) and len(v)==2 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in v) and 0<=v[0]<=v[1]
def inspect(row):
    h=row['history'];old=h[0];cur=h[-1];i,s,w=(row[k] for k in ('lexeme','source','word'))
    need([z['checkpoint'] for z in h]==['V181','D326','D329','D336','D337'],'snapshot order')
    need(cur['IPM'][1] is None,'unresolved current slot')
    # compare.py already checked historical canonical IDs and literal words before serializing.
    need(all('IPM' in z and 'source_sha256' in z and 'evidence' in z for z in h),'historical record shape')
    claims={};conflicts=[];observations=[]
    for z in h:
        ev=z['evidence'];conflicts.extend(ev.get('conflicts',[]))
        scan=z.get('rescan') or {}
        if scan.get('observed_exact_spelling_IPM') is not None or scan.get('exact_rows') or scan.get('variant_rows'):
            observations.append(dict(checkpoint=z['checkpoint'],rescan=scan))
        for proof in ev.get('proofs',[]):
            if not isinstance(proof,dict):continue
            for key in ('IPM','prior_IPM','previous_IPM'):
                iv=proof.get(key)
                if not finite(iv):continue
                k=J([proof,key])
                if k not in claims:claims[k]=dict(field=key,IPM=iv,proof=proof,checkpoints=[])
                claims[k]['checkpoints'].append(z['checkpoint'])
    past=[dict(checkpoint=z['checkpoint'],IPM=z['IPM'],point=z['point'],state=z['state'],source_sha256=z['source_sha256'])
          for z in h[:-1] if finite(z['IPM'])]
    oldscan=old.get('rescan') or {}
    if past:
        # In this specific historical audit only two finite prior rows exist;
        # both had a conditional spelling envelope from an obsolete revision.
        reason='obsolete_source_revision_and_unresolved_lexical_identity' if past[-1]['source_sha256']!=cur['source_sha256'] and cur['scope'] is None else 'prior_finite_requires_independent_validation'
    elif row['original_exact_rows'] or row['original_casefold_rows'] or observations:
        reason='positive_original_observation_requires_lexical_identity'
    elif claims:
        reason='historical_proof_claim_requires_independent_validation'
    else:
        reason='no_historical_finite_IPM_or_original_spelling_observation'
    return dict(lexeme=i,source=s,language=row['language'],word=w,old_IPM=old['IPM'],old_point=old['point'],
                old_state=old['state'],old_rescan_state=oldscan.get('state'),current_IPM=cur['IPM'],
                current_state=cur['state'],old_source_sha256=old['source_sha256'],current_source_sha256=cur['source_sha256'],
                finite_historical_rows=past,finite_historical_proof_claims=list(claims.values()),
                original_spelling_observations=observations,conflicts=conflicts,reason=reason,
                automatic_restoration_permitted=False)
def main(a):
    need(sha(a.history)==PIN,'verified exact history input')
    a.out.mkdir(parents=True,exist_ok=False)
    rows=[]
    with gzip.open(a.history,'rt',encoding='utf8') as f:
        for line in f:rows.append(inspect(json.loads(line)))
    need(len(rows)==802 and len({(r['lexeme'],r['source']) for r in rows})==802,'complete exact residual roster')
    stats=C.Counter(r['reason'] for r in rows)
    oldstates=C.Counter(r['old_state'] for r in rows);rescans=C.Counter(r['old_rescan_state'] for r in rows)
    claims=[r for r in rows if r['finite_historical_proof_claims'] or r['finite_historical_rows'] or r['original_spelling_observations']]
    report=dict(checkpoint='D337-historical-restoration-review',residual_rows=len(rows),history_sha256=PIN,
                old_snapshot='V181 exact original pre-reconstruction input',
                original_pre_reconstruction_table_not_present_by_design=True,
                finite_historical_rows=sum(bool(r['finite_historical_rows']) for r in rows),
                finite_proof_claim_rows=sum(bool(r['finite_historical_proof_claims']) for r in rows),
                positive_historical_proof_claim_rows=sum(any(p['IPM'][1]>0 for p in r['finite_historical_proof_claims']) for r in rows),
                historical_spelling_observation_rows=sum(bool(r['original_spelling_observations']) for r in rows),
                old_state_census=dict(oldstates),old_rescan_state_census=dict(rescans),reason_census=dict(stats),
                automatically_restored=0,source_slots_changed=0,production_changed=False,
                complete_historical_review=True,complete_IPM_recovery=False)
    with (a.out/'review.jsonl.gz').open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for r in rows:g.write((J(r)+'\n').encode())
    (a.out/'finite-claims.json').write_text(J(claims)+'\n',encoding='utf8')
    report['review_sha256']=sha(a.out/'review.jsonl.gz')
    report['finite_claims_sha256']=sha(a.out/'finite-claims.json')
    (a.out/'review-receipt.json').write_text(J(report)+'\n',encoding='utf8')
    print('HISTORICAL_REVIEW',J(report),flush=True)
    print('CLAIMS',J([dict(lexeme=r['lexeme'],word=r['word'],source=r['source'],reason=r['reason'],
                           historical_rows=r['finite_historical_rows'],
                           claims=[dict(IPM=p['IPM'],field=p['field'],checkpoints=p['checkpoints']) for p in r['finite_historical_proof_claims']])
                       for r in claims]),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('history','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())

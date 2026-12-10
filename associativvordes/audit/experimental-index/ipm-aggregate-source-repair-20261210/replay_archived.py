#!/usr/bin/env python3
"""Replay the actual archived pre-lemmatization inputs, not guessed gates.

The archived files are immutable Git blobs created before lemmatization.
Recover integer token counts from their six-decimal IPM, independently
check the native count observations, conserve all historical eligible mass.
Any unexplained native count or incomplete candidate inventory is retained
as uncertainty. This is a separate experimental source, not a gold corpus.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,json,sys,unicodedata
from pathlib import Path
from rebuild import SPEC,original,m,source_heads,J,need,sha,write,gz_write,norm,valid
LOCK={
'en':('498481fd2deb25c568ed812b2dabee612df5c6b9','515037dbf4e6e51dca67cbff6ef699fe3f8b96bd','bnc-clean2.cleaned_ipm6.json'),
'es':('8091a177d9d7ba763b85be9b26396981b5e6a060','f01583737da5cbc9c85823d53fd02e16df65009a','es_wordlist.cleaned_recommended_min100_ipm6.json')
}
Q=D.Decimal('.000001')
def gitsha(p):
    h=hashlib.sha1(f'blob {p.stat().st_size}\0'.encode())
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def archived(p,N,blob):
    need(gitsha(p)==blob,'exact historical pre-lemma Git blob')
    o=json.loads(p.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal)
    r={};err=[]
    for rank,row in o.items():
        (w,v),=row.items();v=D.Decimal(v)
        need(w and w not in r and v>=0,'unique historical surface row')
        n=int((v*N/1000000).to_integral_value(rounding=D.ROUND_HALF_UP))
        need(n>=0,'nonnegative historical count')
        replay=(D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP)
        if abs(replay-v)>Q/2:err.append([rank,w,str(v),n,str(replay)])
        r[w]=n
    return r,err
def run(a):
    s,N,pin=SPEC[a.language];commit,blob,filename=LOCK[a.language]
    manifest=json.loads(a.manifest.read_bytes())
    need(sha(a.manifest)==m.MANIFEST and manifest[s]['sha256']==pin,'approved source manifest')
    need(sha(a.approved/s)==manifest[s]['adapted_sha256'],'approved lemma list')
    a.out.mkdir(parents=True,exist_ok=False)
    h,err=archived(a.historical,N,blob)
    report=dict(source=s,source_sha256=pin,approved_sha256=manifest[s]['adapted_sha256'],
                historical_prelemma_commit=commit,historical_prelemma_blob=blob,historical_prelemma_filename=filename,
                historical_prelemma_sha256=sha(a.historical),historical_surface_rows=len(h),
                historical_denominator=N,historical_reconstructed_mass=sum(h.values()),rounding_disagreements=len(err),
                candidate_inventory_not_proven_exhaustive=True,source_replacement_experimental_only=True,
                true_lexical_IPM_certified=False,sense_IPM_certified=False,production_changed=False,complete_surface_replay=False)
    if err or sum(h.values())!=N:
        report['state']='archived_integer_count_or_denominator_disagreement'
        gz_write(a.out/'rounding-disagreements.jsonl.gz',err)
        write(a.out/'receipt.json',report);print('ARCHIVED_ALLOCATION',J(report),flush=True);return
    exact=C.Counter();low=C.Counter();cut=C.Counter();native_mass=0;rows=0
    # Historical Spanish cleaning explicitly excluded all-capital and CamelCase noise.
    case_modes=('not_upper_multi','lower_or_title','lower_only','no_internal_upper')
    case_counts={mode+suffix:C.Counter() for mode in case_modes for suffix in ('','_min100')}
    case_examples=C.defaultdict(list)
    slr_exact=C.Counter();slr_event_disagreements=0;slr_events=0
    high=set(sorted(h,key=h.get,reverse=True)[:30])
    for j,w,n,adj in original(a):
        rows+=1;native_mass+=n
        need(n>=0,'native nonnegative counts')
        exact[w]+=n
        k=norm(w.strip());low[k]+=n
        if n>=100:cut[k]+=n
        if a.language=='es':
            v=unicodedata.normalize('NFKC',w.strip()).strip('.,;:!?¿¡\"\'“”‘’«»()[]{}<>…')
            key=v.lower()
            if key in h:
                x=v.islower() or v.istitle();y=not any(ch.isupper() for ch in v[1:])
                slr_event_disagreements+=x!=y
                if x:slr_exact[key]+=n;slr_events+=1
        if a.language=='es' and k in h:
            if k in high:case_examples[k].append([w,n])
            v=w.strip()
            modes={'not_upper_multi':not (len(v)>1 and v.isupper()),'lower_or_title':v.islower() or v.istitle(),
                   'lower_only':v.islower(),'no_internal_upper':not any(c.isupper() for c in v[1:])}
            for mode,ok in modes.items():
                if ok:
                    case_counts[mode][k]+=n
                    if n>=100:case_counts[mode+'_min100'][k]+=n
    if a.language=='es':
        need((rows,native_mass)==(2976458,1030901626),'SLR original census')
        need(slr_exact==C.Counter(h) and sum(slr_exact.values())==N,'entire historical Spanish vector reproduced exactly')
        report.update(historical_native_count_rule='NFKC; strip standard edge punctuation; retain lowercase/titlecase; exact archived eligible key set',
                      historical_native_count_rule_verified_all_rows=True,historical_native_event_selection_count=slr_events,
                      alternate_case_rule_event_disagreements=slr_event_disagreements)
    native_stats=C.Counter();native_mismatches=[];verified={};unknown=C.Counter()
    diagnostics={mode:dict(matched_rows=sum(v[norm(w.strip())]==n for w,n in h.items()),matched_mass=sum(n for w,n in h.items() if v[norm(w.strip())]==n)) for mode,v in case_counts.items()}
    report['documented_case_filter_diagnostics']=diagnostics
    report['high_frequency_case_observations']=[dict(surface=w,archived_count=h[w],native_variants=sorted(case_examples[w],key=lambda z:-z[1])[:30],mode_counts={k:v[norm(w.strip())] for k,v in case_counts.items()}) for w in sorted(high,key=lambda w:-h[w])[:10]] if a.language=='es' else []
    for w,n in h.items():
        k=norm(w.strip());v={'exact':exact[w],'lowercase_NFC':low[k],'min100_before_lowercase_NFC':cut[k]}
        if a.language=='es':v.update({mode:counts[k] for mode,counts in case_counts.items()});v['verified_historical_native_rule']=slr_exact[w]
        modes=sorted(x for x,z in v.items() if z==n)
        if modes:
            verified[w]=n
            native_stats['matched_rows']+=1;native_stats['matched_mass']+=n
            for z in modes:native_stats['mode_'+z]+=1
        else:
            native_mismatches.append(dict(surface=w,archived_count=n,native_observations=v))
            native_stats['unverified_rows']+=1;native_stats['unverified_mass']+=n
            unknown[w]+=n
    need(sum(verified.values())+sum(unknown.values())==N,'all archived tokens independently accounted for')
    # A verified event is an exact archived surface row with an independently
    # matching native count. No need to guess why other rows were filtered.
    lock=json.loads(a.morph_lock.read_bytes());inv,mi=m.um_index(a.morph/lock[a.language][0],lock[a.language])
    lk,li=m.lookup_index(a.language,a.lookup)
    identity,pins=source_heads(a,manifest,None)
    heads=identity|{h for vals in inv.values() for h,_ in vals}|{h for vals in lk.values() for h in vals}
    groups=C.Counter();stat=C.Counter()
    for w,n in verified.items():
        if not n:continue
        k=norm(w.strip())
        v={h for h,_ in inv.get(k,())}|lk.get(k,set())
        if k in heads and valid(k):v.add(k)
        if not v:unknown[w]+=n;stat['no_attested_candidate_mass']+=n;continue
        groups[tuple(sorted(v))]+=n
        stat['ambiguous_mass' if len(v)>1 else 'singleton_inventory_mass']+=n
    U=sum(unknown.values())
    need(sum(groups.values())+U==N,'exact allocation token conservation')
    # Preserve the uncertainty of unmatched historical source rows.
    p=a.out/'allocation-groups.jsonl.gz';gz_write(p,([list(v),n] for v,n in sorted(groups.items())))
    gz_write(a.out/'unassigned-surface-counts.jsonl.gz',(dict(surface=w,count=n) for w,n in sorted(unknown.items()) if n))
    gz_write(a.out/'native-count-disagreements.jsonl.gz',native_mismatches)
    lo=C.Counter();hi=C.Counter()
    for v,n in groups.items():
        for h in v:hi[h]+=n
        if len(v)==1:lo[v[0]]+=n
    q=a.out/'conditional-lemma-intervals.jsonl.gz'
    def ipm(n,mode):return str((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
    gz_write(q,(dict(lemma=h,conditional_known_count_lower=lo[h],conditional_known_count_upper=hi[h],
        conditional_IPM_including_unassigned_mass=['0.000000',ipm(min(N,hi[h]+U),D.ROUND_CEILING)]) for h in sorted(hi)))
    report.update(state='complete_historical_count_reconstruction_conditional_allocation',
                  complete_surface_replay=True,denominator=N,original_source_rows=rows,original_raw_mass=native_mass,
                  native_count_statistics=dict(native_stats),all_historical_rows_native_verified=not native_mismatches,
                  groups=len(groups),unassigned_eligible_count=U,candidate_lemma_keys=len(hi),
                  statistics=dict(stat),allocation_groups_sha256=sha(p),lemma_intervals_sha256=sha(q),
                  native_head_identity_source_locks=pins,unimorph=mi,lookup=li)
    write(a.out/'receipt.json',report);print('ARCHIVED_ALLOCATION',J(report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--language',choices=('en','es'),required=True)
    for k in ('raw','historical','manifest','approved','morph-lock','morph','lookup','base','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())

#!/usr/bin/env python3
"""Build a contextual observed-label inventory for the exact reproduced German
subtitle source, plus ambiguity-aware residual allocation. No native model
label is treated as gold linguistic evidence or a certified sense count.
"""
import argparse,collections as C,decimal as D,gzip,json
from pathlib import Path
from rebuild import m,source_heads,J,need,sha,write,gz_write,norm,valid
DE='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
N=155349177
PIN='a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc'
RAW='b3af067a8f398bb50b728f97125c4a3787af500e24ac7d7a39f8213c63b0e418'
PARSED='55cb3450b446149ddadcb0cf0dec6ade1c8378e2fcd223cded232416e1db23a8'
TYPED='5cfa0f77af7ca52ea3446d704487e3d112b326aaeb40c2ad5350e2177f8db337'
UNASSIGNED='abc6de368f60be82020a79fd022a7020278d9c618144591ec093098605983e7b'
def read(p):
    with gzip.open(p,'rt',encoding='utf8') as f:
        for line in f:yield json.loads(line)
def run(a):
    receipt=json.loads((a.native/'receipt.json').read_text())
    need(receipt['complete_native_contextual_recovery'] and receipt['full_published_surface_count_parity_verified'] and receipt['mismatched_surface_rows']==0,'entire source parity')
    need(receipt['frequency_sha256']==PIN and receipt['source_archive_sha256']==RAW and receipt['parsed_archive_sha256']==PARSED and receipt['published_eligible_count']==N,'exact recovered native source')
    need(receipt['native_annotation_tokens']==144236865 and receipt['unassigned_source_tokens']==11112312,'native token census')
    p=a.native/'typed-surface-lemma-counts.jsonl.gz';q=a.native/'unassigned-surface-counts.jsonl.gz'
    need(sha(p)==TYPED and sha(q)==UNASSIGNED,'exact native observations')
    manifest=json.loads(a.original_manifest.read_bytes());cur=json.loads(a.manifest.read_bytes())
    need(sha(a.original_manifest)==m.MANIFEST and manifest[DE]['sha256']==PIN and cur[DE]['sha256']==PIN,'source manifest identity')
    lock=json.loads(a.morph_lock.read_bytes());inv,mi=m.um_index(a.morph/lock['de'][0],lock['de'])
    lk,li=m.lookup_index('de',a.lookup);a.language='de'
    identity,pins=source_heads(a,manifest,None)
    heads=identity|{h for vals in inv.values() for h,_ in vals}|{h for vals in lk.values() for h in vals}
    a.out.mkdir(parents=True,exist_ok=False)
    groups=C.Counter();typed=C.Counter();residual=C.Counter();surface=C.Counter();seen=0
    for z in read(p):
        w,h,pos,n=z['surface'],z['lemma'],z['upos'],z['count'];need(type(n) is int and n>0,'positive contextual count')
        surface[w]+=n;seen+=n
        # The exact observed head and POS are saved independently, even
        # when the label is not an eligible lexical head.
        typed[h,pos]+=n
        if valid(h):groups[(h,)]+=n
        else:residual[w]+=n
    need(seen==receipt['native_annotation_tokens'],'complete assigned count mass')
    un=0
    for z in read(q):
        w,n=z['surface'],z['count'];need(type(n) is int and n>0,'positive unresolved count')
        residual[w]+=n;surface[w]+=n;un+=n
    need(un==receipt['unassigned_source_tokens'] and sum(surface.values())==N,'complete unassigned count mass')
    # Independently replay full original surface histogram, not merely mass.
    need(sha(a.frequency)==PIN,'original publisher frequency bytes')
    expected={}
    with a.frequency.open(encoding='utf8') as f:
        for line in f:
            w,n=line.rstrip('\r\n').rsplit(maxsplit=1);n=int(n)
            if valid(norm(w.strip())):expected[w]=n
    need(surface==C.Counter(expected),'exact independent source vector')
    unresolved=C.Counter();stat=C.Counter()
    for w,n in sorted(residual.items()):
        k=norm(w.strip());v={h for h,_ in inv.get(k,())}|lk.get(k,set())
        if k in heads and valid(k):v.add(k)
        if not v:unresolved[w]+=n;continue
        groups[tuple(sorted(v))]+=n
        stat['residual_candidate_mass']+=n
        stat['residual_ambiguous_mass']+=n if len(v)>1 else 0
    U=sum(unresolved.values())
    need(sum(groups.values())+U==N,'full event conservation after contextual residual allocation')
    f=a.out/'allocation-groups.jsonl.gz';gz_write(f,([list(v),n] for v,n in sorted(groups.items())))
    g=a.out/'contextual-typed-counts.jsonl.gz';gz_write(g,(dict(lemma=h,upos=p,count=n) for (h,p),n in sorted(typed.items())))
    gz_write(a.out/'unassigned-surface-counts.jsonl.gz',(dict(surface=w,count=n) for w,n in sorted(unresolved.items())))
    lo=C.Counter();hi=C.Counter()
    for v,n in groups.items():
        for h in v:hi[h]+=n
        if len(v)==1:lo[v[0]]+=n
    Q=D.Decimal('.000001')
    def ipm(n,mode):return str((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
    t=a.out/'conditional-lemma-intervals.jsonl.gz'
    gz_write(t,(dict(lemma=h,conditional_known_count_lower=lo[h],conditional_known_count_upper=hi[h],
        conditional_IPM_including_unassigned_mass=['0.000000',ipm(min(N,hi[h]+U),D.ROUND_CEILING)]) for h in sorted(hi)))
    r=dict(source=DE,source_sha256=PIN,approved_sha256=cur[DE]['adapted_sha256'],
        complete_surface_replay=True,all_historical_rows_native_verified=True,rounding_disagreements=0,denominator=N,
        historical_denominator=N,historical_reconstructed_mass=N,historical_surface_rows=len(expected),
        historical_prelemma_commit='525f9b560de45753a5ea01069454e72e9aa541c6',historical_prelemma_blob=None,
        historical_prelemma_sha256=PIN,historical_prelemma_filename='de_full.txt',
        complete_native_contextual_recovery=True,native_annotation_not_gold=True,
        native_contextual_observed_count=seen,native_contextual_unassigned_count=un,
        native_contextual_source_receipt=receipt,native_typed_counts_sha256=sha(g),
        groups=len(groups),unassigned_eligible_count=U,candidate_lemma_keys=len(hi),
        allocation_groups_sha256=sha(f),lemma_intervals_sha256=sha(t),statistics=dict(stat),
        native_head_identity_source_locks=pins,unimorph=mi,lookup=li,
        candidate_inventory_not_proven_exhaustive=True,source_replacement_experimental_only=True,
        actual_lexical_IPM_certified=False,sense_IPM_certified=False,production_changed=False)
    write(a.out/'receipt.json',r)
    print('DE_CONTEXTUAL_ALLOCATION',J({k:v for k,v in r.items() if k!='native_contextual_source_receipt'}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('native','frequency','manifest','original-manifest','approved','morph-lock','morph','lookup','base','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())

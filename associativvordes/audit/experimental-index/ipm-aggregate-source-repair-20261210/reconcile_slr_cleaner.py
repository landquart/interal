#!/usr/bin/env python3
"""Compare archived SLR counts against documented case/noise normalization
variants. This is diagnostic only: a match must hold across every archived
row, not merely the denominator, before a historical cleaner is recovered.
"""
import argparse,collections as C,decimal as D,gzip,json,re,unicodedata as U
from pathlib import Path
from replay_archived import archived,LOCK,SPEC,original,need,J,write,sha
Q=D.Decimal('.000001')
ALPHA='abcdefghijklmnopqrstuvwxyzáéíóúüñ'
def edge(w,keep):
    i=0;j=len(w)
    while i<j and not keep(w[i]):i+=1
    while j>i and not keep(w[j-1]):j-=1
    return w[i:j]
def run(a):
    a.language='es';s,N,pin=SPEC['es'];commit,blob,_=LOCK['es']
    h,err=archived(a.historical,N,blob);need(not err and sum(h.values())==N,'exact archived input')
    a.out.mkdir(parents=True,exist_ok=False)
    modes=('literal','nfc','nfkc','edge_punct','edge_punct_symbol','edge_spanish_marks','edge_standard_marks','lead_punct','edge_punct_nfkc','edge_punct_symbol_nfkc','edge_standard_marks_nfkc')
    cases=('all','lower_title','no_internal_upper','not_upper_multi')
    counts={f'{m}:{c}:{gate}':C.Counter() for m in modes for c in cases for gate in ('all','min100')}
    focus=set(sorted(h,key=h.get,reverse=True)[:30]);witness=C.defaultdict(list);rowcount=mass=0
    for _,w,n,_ in original(a):
        rowcount+=1;mass+=n;w=w.strip()
        if not w:continue
        nfc=U.normalize('NFC',w);nfkc=U.normalize('NFKC',w)
        cv={'literal':w,'nfc':nfc,'nfkc':nfkc,
            'edge_punct':edge(nfc,lambda c:U.category(c)[0]!='P'),
            'edge_punct_symbol':edge(nfc,lambda c:U.category(c)[0] not in 'PS'),
            'edge_spanish_marks':nfc.strip('¿¡'),
            'edge_standard_marks':nfc.strip('.,;:!?¿¡\"\'“”‘’«»()[]{}<>…'),
            'lead_punct':nfc.lstrip('¿¡\"\'“”‘’«»'),
            'edge_punct_nfkc':edge(nfkc,lambda c:U.category(c)[0]!='P'),
            'edge_punct_symbol_nfkc':edge(nfkc,lambda c:U.category(c)[0] not in 'PS'),
            'edge_standard_marks_nfkc':nfkc.strip('.,;:!?¿¡\"\'“”‘’«»()[]{}<>…')}
        for mode,v in cv.items():
            k=v.lower()
            if k not in h:continue
            if k in focus and mode!='literal' and w.lower()!=k:
                witness[k].append([w,n,mode])
            cs=['all']
            if v.islower() or v.istitle():cs.append('lower_title')
            if not any(c.isupper() for c in v[1:]):cs.append('no_internal_upper')
            if not (len(v)>1 and v.isupper()):cs.append('not_upper_multi')
            for c in cs:
                counts[f'{mode}:{c}:all'][k]+=n
                if n>=100:counts[f'{mode}:{c}:min100'][k]+=n
    need((rowcount,mass)==(2976458,1030901626),'original raw census')
    stats=[]
    for mode,c in counts.items():
        diff={w:c[w]-n for w,n in h.items() if c[w]!=n}
        stats.append(dict(mode=mode,matched_rows=len(h)-len(diff),matched_mass=N-sum(h[w] for w in diff),
                          absolute_count_error=sum(abs(x) for x in diff.values()),count_error=sum(diff.values())))
    stats.sort(key=lambda x:(-x['matched_rows'],x['absolute_count_error'],x['mode']))
    best=stats[0]['mode'];d=counts[best]
    focusrows=[dict(surface=w,archived=h[w],best_count=d[w],error=d[w]-h[w],normalized_raw_variants=sorted(witness[w],key=lambda x:-x[1])[:40]) for w in sorted(focus,key=h.get,reverse=True)]
    from rebuild import gz_write
    gz_write(a.out/'best-vector-disagreements.jsonl.gz',(dict(surface=w,archived_count=n,reconstructed_count=d[w],error=d[w]-n) for w,n in sorted(h.items()) if d[w]!=n))
    out=dict(source=s,source_sha256=pin,historical_prelemma_commit=commit,historical_prelemma_blob=blob,
             denominator=N,archived_rows=len(h),results=stats,exact_vector_modes=[x['mode'] for x in stats if x['matched_rows']==len(h)],
             high_frequency_observations=focusrows,best_mode_not_approved=True,source_replaced=False,production_changed=False)
    write(a.out/'receipt.json',out);print('SLR_HISTORICAL_FILTER',J(dict(out,high_frequency_observations=focusrows[:5])),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('raw','historical','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())

#!/usr/bin/env python3
"""Identify historical French denominator from native count / six-decimal IPM
rounding intersection; diagnose residual cleaner discrepancies without guessing
their eligibility rule. Keep independently matched rows separate."""
import sys,json,collections as C,decimal as D,hashlib,gzip
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'wacky-denominators-20261210'))
from rebuild import normal,sha,need,J,ipm,member_bytes,MANIFEST,SPEC
raw,approved,manifest,out=map(Path,sys.argv[1:])
need(sha(manifest)==MANIFEST,'manifest')
s=SPEC['fr'][0];m=json.loads(manifest.read_text())[s]
need(sha(raw)==m['sha256'] and sha(approved)==m['adapted_sha256'],'source locks')
old={w:(r,v) for r,o in json.loads(approved.read_bytes(),parse_float=D.Decimal,parse_int=D.Decimal).items() for w,v in o.items()}
counts=C.Counter();forms=C.defaultdict(C.Counter);mass=rows=0;h=hashlib.sha256();tail=b''
for ch in member_bytes(raw):
    h.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
    for line in lines:
        n,b=line.rstrip(b'\r').split(b'\t',1);n=int(n)
        need(n>0,'count');mass+=n;rows+=1
        w=b.decode('latin1');k=normal(w)
        if k in old:counts[k]+=n;forms[k][w]+=n
need(not tail.strip() and (rows,mass,h.hexdigest())==(5182078,1613814648,'479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4'),'source census')
D.getcontext().prec=60
half=D.Decimal('0.0000005');M=D.Decimal(1000000)
anchors=sorted(old,key=lambda w:-old[w][1])[:10]
lower=max(D.Decimal(counts[w])*M/(old[w][1]+half) for w in anchors)
upper=min(D.Decimal(counts[w])*M/(old[w][1]-half) for w in anchors)
N=int(lower)+1
need(lower<N<=upper<N+1,'unique denominator under top native anchor counts')
need(all(ipm(counts[w],N)==old[w][1] for w in anchors),'anchors exact')
out.mkdir(parents=True,exist_ok=False)
matched=[];unmatched=[];oldsum=0
for w,(r,v) in old.items():
    n=int((v*N/M).quantize(D.Decimal(1),rounding=D.ROUND_HALF_UP))
    need(ipm(n,N)==v,'unique historical count inverse')
    oldsum+=n
    if n==counts[w]:matched.append((r,w,n))
    else:unmatched.append(dict(rank=r,head=w,old_IPM=str(v),old_count=n,native_normalized_count=counts[w],native_raw_spellings=dict(forms[w])))
need(oldsum==N,'old denominator equals displayed count vector')
p=out/'matched-native-raw-export-IPM.jsonl.gz'
with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
    for r,w,n in matched:g.write((J(dict(rank=r,head=w,count=n,IPM=str(ipm(n,mass))))+'\n').encode())
(out/'unmatched-cleaner-rows.json').write_text(J(unmatched)+'\n')
r=dict(source=s,original_sha256=sha(raw),approved_sha256=sha(approved),original_export_mass=mass,original_export_rows=rows,
       denominator_inferred_under_native_anchors=N,denominator_integer_unique_under_anchors=True,anchor_words=anchors,
       old_count_vector_mass=oldsum,old_denominator_equals_cutoff_vector=True,
       approved_rows=len(old),native_numerator_matched=len(matched),native_numerator_unmatched=len(unmatched),
       full_historical_eligibility_reproduced=False,raw_export_normalization_only=True,not_official_corpus_total_claim=True,
       raw_export_matched_rows_sha256=sha(p),unmatched_sha256=sha(out/'unmatched-cleaner-rows.json'),production_changed=False,
       source_replacement_authorized=False,semantic_lemma_accuracy_certified=False,complete=False)
(out/'receipt.json').write_text(J(r)+'\n')
print('FRENCH_NATIVE_RECEIPT',J(r),flush=True)

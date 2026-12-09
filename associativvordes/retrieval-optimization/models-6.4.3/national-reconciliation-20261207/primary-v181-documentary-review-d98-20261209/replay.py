#!/usr/bin/env python3
"""Gate original BNC contextual work before expensive XML scans."""
import argparse,collections,gzip,hashlib,json
from decimal import Decimal
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('raw','approved','d94','d90','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'approved':'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
      'd94':'08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a',
      'd90':'2e3f2640c1942d91240cbe28d94a0619a69222c5711d5fdbf8f3f7724da61061'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawfiles={'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
          'en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
if any(sha(getattr(a,k))!=h for k,h in pins.items()) or any(sha(a.raw/k)!=h for k,h in rawfiles.items()):
    raise ValueError('input drift')
d94=json.loads(a.d94.read_text())['profiles']['en']
d90=json.loads(a.d90.read_text())
# Frozen documented safe comparators for already present English models.
witness={'state','status','statement','liberal','liberality','liberalism','companion','companionship','companionable','expose','exposition'}
target=set(d94)|set(d90['profiles'])|witness
alias=json.loads(gzip.decompress((a.raw/'en_lookup.gz').read_bytes()))
d=collections.defaultdict(list)
for i,l in enumerate((a.raw/'bnc-clean2.num').open(encoding='utf-8'),1):
    w,n,*_=l.split()
    head=alias.get(w,w)
    if head in target:d[head].append([i,w,int(n)])
approved={w:(r,v) for r,row in json.loads(a.approved.read_text(),parse_float=Decimal).items()
          for w,v in row.items() if w in target}
def ips(n):return Decimal(n)*1_000_000/95796123
q=Decimal('.000001')
statuses=collections.Counter(); result={}
for w in sorted(target):
    a0=approved.get(w)
    loci=d[w]
    sum_count=sum(xs[2] for xs in loci)
    total_then_round=ips(sum_count).quantize(q)
    per_form_rounded=sum(ips(xs[2]).quantize(q) for xs in loci)
    exact_frontier_keys=(d94[w]['scoped_keys'] if w in d94 else [z for z in d90['exact_scopes'] if z[2][1] == {'stablemate':307646,'stableyard':625252,'stableman':129947,'stablehand':578411,'stablemaster':574818,'outstable':297276,'unstable':44482}.get(w)] if w in d90['profiles'] else [])
    if a0 is None:state='approved_row_missing_no_zero'
    elif not loci:state='no_raw_preimage_with_current_lookup'
    elif a0[1]==per_form_rounded:state='per_form_rounding_parity_review_context_if_scope_allows'
    elif a0[1]==total_then_round:state='aggregate_rounding_only_provenance_open'
    else:state='divergent_no_transfer_without_original_provenance'
    statuses[state]+=1
    result[w]=dict(state=state,raw_literals_and_line_number=loci,raw_tokens=sum_count,
        raw_IPM_round_last=str(total_then_round),raw_IPM_round_each_then_sum=str(per_form_rounded),
        published_row=[a0[0],str(a0[1])] if a0 else None,exact_residual_scope_keys=exact_frontier_keys,
        is_documented_control_only=w in witness)
out=dict(schema='interal-v181-bnc-preimage-preflight/1',source_locks=pins,raw_locks=rawfiles,
         scope_unchanged=True,canonical_changes=False,counted_resolution=False,proof_type='numerical_gate_not_typed_locus_or_scope_proof',
         words=len(target),count_by_status=statuses,proofs=result)
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
print(dict(statuses))

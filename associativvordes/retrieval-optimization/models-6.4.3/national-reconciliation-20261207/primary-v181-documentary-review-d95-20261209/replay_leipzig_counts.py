#!/usr/bin/env python3
"""Prove the minimum shared count denominator of the locked German adaptation.

This reverses scale/rounding of the published table only; it does not recover
original lexeme identity, unnormalized case, token tags, or original coverage.
"""
import argparse, hashlib, json, math
from decimal import Decimal
from functools import reduce
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
pin='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
raw=a.source.read_bytes()
if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('locked lexical table changed')
d=json.loads(raw,parse_float=Decimal)
if len(d)!=356443:raise ValueError('expected full approved table')
scale=10**12
rows=[]
for rank,row in d.items():
    if not rank.isdigit() or len(row)!=1:raise ValueError('malformed rank row')
    (word,ipm),=row.items()
    micro=ipm*1_000_000
    if micro!=int(micro) or micro<=0:raise ValueError('nonpositive or overprecise published value')
    rows.append((int(micro),rank,word))
least=min(x[0] for x in rows)
low=(2*scale+(2*least+1)-1)//(2*least+1)
high=(2*scale)//(2*least-1)
def undo(m,d):
    q=(m*d+scale//2)//scale
    return q if abs(q*scale-m*d)*2<=d else None
tested=[]
for den in range(low,high+1):
    if any(undo(m,den) is None for m,_,_ in rows[:200]):
        continue
    ns=[undo(m,den) for m,_,_ in rows]
    if None not in ns:tested.append((den,ns))
if len(tested)!=1:raise ValueError('no unique low denominator')
den,ns=tested[0]
if sum(ns)!=den or reduce(math.gcd,ns)!=1:raise ValueError('not primitive full normalization')
targets={'datei','dateien','präposition','präpositionen','mirakelfrucht','kontextsensitiv','absolutzahlung','absolutzählung','extraordinär'}
selected={w:[] for w in sorted(targets)}
for (m,r,w),n in zip(rows,ns):
    if w.casefold() in targets:selected[w.casefold()].append([r,w,m,n])
out=dict(approved_sha256=pin,original_corpus_release=None,original_lineage_reconciled=False,
         denominator_minimum_primitive=den,unique_one_token_denominator_search=[low,high],
         recovered_count_sum=sum(ns),count_gcd=reduce(math.gcd,ns),entries=len(rows),
         measured_ipm_sum=str(Decimal(sum(m for m,_,_ in rows))/1_000_000),
         compact_row_fields=['approved_rank','approved_spelling','approved_microIPM','recovered_normalized_count'],
         literal_normalized_rows=selected,case_aliases_certified=False,case_or_sense_frequency_applied=False,
         canonical_changes=False,counted_resolution=False)
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
print(den,len(rows))

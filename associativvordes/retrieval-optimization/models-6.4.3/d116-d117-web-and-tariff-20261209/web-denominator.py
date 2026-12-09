#!/usr/bin/env python3
"""Verify the unique approved-index denominator without inventing raw lineage."""
import argparse,collections,decimal,hashlib,json,sys,unicodedata
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('approved','raw','code','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True;sys.path.insert(0,str(a.code.resolve()))
from read_public_7z import member_bytes
def dig(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
ap='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
rawpin='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
if sha(a.approved)!=ap or sha(a.raw)!=rawpin:raise ValueError('input lock mismatch')
D=decimal.Decimal; N=10**12
published={w:int(v*1_000_000) for z in json.loads(a.approved.read_bytes(),parse_float=D).values() for w,v in z.items()}
assert len(published)==133124
# File declares minimum count 100: test this hypothesis over the entire table.
m=min(published.values()); k=100
lo=(2*k*N+2*m)//(2*m+1);hi=2*k*N//(2*m-1)
def nearest(x):return (x+N//2)//N
def within(n,d):
    t=n*d;return 2*abs(nearest(t)*N-t)<=d
candidate=list(range(lo,hi+1))
for n in sorted(set(published.values()),reverse=True):
    candidate=[d for d in candidate if within(n,d)]
    if len(candidate)<=1:break
den,=candidate
reb={w:nearest(v*den) for w,v in published.items()}
assert all(within(v,den) for v in published.values())
assert sum(reb.values())==den and min(reb.values())==100
assert den==1774340186
forms={'anime','animes','animé','animés','animation','animations'}
def norm(s):return unicodedata.normalize('NFC',s.casefold())
sums=collections.Counter(); literal=collections.Counter()
window=collections.defaultdict(list);hh=hashlib.sha256();buf=b'';rawsum=0;rows=0
for blob in member_bytes(a.raw):
    hh.update(blob); rr=(buf+blob).split(b'\n');buf=rr.pop()
    for line in rr:
        n,sep,wb=line.removesuffix(b'\r').partition(b'\t')
        if not sep or not n.isdigit():raise ValueError('corrupt unigram')
        rows+=1;n=int(n);rawsum+=n;w=wb.decode('latin1')
        k=norm(w)
        if k in published or k in forms:
            sums[k]+=n
        if w in published or k in forms:literal[w]+=n
        if k in forms:window[k].append([rows,w,n])
assert not buf.strip() and (rows,rawsum,hh.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
counts=collections.Counter()
for w,x in reb.items():
    counts['literal_parity']+=literal[w]==x
    counts['casefold_parity']+=sums[w]==x
    counts['raw_casefold_above']+=sums[w]>x
    counts['raw_casefold_below']+=sums[w]<x
out={'schema':'stage643-national-en-web-denominator-and-raw-target-witness/1',
     'approved_hash':ap,'pin_original_archive':rawpin,'raw_data_sha256':hh.hexdigest(),
     'truncation_min_hypothesis':100,'initial_denominator_bounds':[lo,hi],'unique_denominator':den,
     'all_approved_engine_numeric_rows_reproduced':len(reb),'sum_recovered_counts':sum(reb.values()),
     'raw_original_rows':rows,'raw_original_sum':rawsum,'raw_reconciliation_overall':dict(counts),
     'target_rows':{w:{'approved_derived_n':reb.get(w),'original_literal_and_casefold_rows':window[w],
         'casefold_raw_count':sums[w],'row_exact_count_match':w in reb and sums[w]==reb[w]} for w in sorted(forms)},
     'implicit_missing_row_cap_not_transferred':True,'strict_pruning_asserted':False,
     'canonical_changes':False,'counted_acceptance_delta':0}
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(den,counts,{w:(reb.get(w),sums[w]) for w in sorted(forms)})

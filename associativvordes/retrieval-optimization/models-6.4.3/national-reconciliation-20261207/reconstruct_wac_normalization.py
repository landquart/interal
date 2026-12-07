#!/usr/bin/env python3
"""Infer reproducible normalized aggregation and reject unmatched release totals."""
from collections import defaultdict
from pathlib import Path
import argparse,hashlib,html,json,re,string,unicodedata
from read_public_7z import member_bytes
from scan_wac_source_match import P,sha
PUNCT=string.punctuation+'«»‘’“”…„‚‹›•–—−·'
PUNCT_NO_HYPHEN=PUNCT.replace('-','')
# Matching raw-to-cleaned processes are hypotheses, not lexical scopes.
ALPHA=re.compile(r'^[^\W\d_]+$')
EDGE=re.compile(r"^[^\w]*|[^\w]*$")
TRAN=str.maketrans({'’':"'",'‘':"'",'­':'','‐':'-','‑':'-','–':'-','—':'-'})
def propose(w):
    s=w.lower(); yield s
    if ALPHA.fullmatch(s):
        for _ in range(8):yield s
        return
    yield s.strip(PUNCT)
    yield s.strip(PUNCT_NO_HYPHEN)
    yield EDGE.sub('',s)
    ss=unicodedata.normalize('NFKC',s).translate(TRAN)
    yield ss.strip(PUNCT)
    yield ss.strip(PUNCT_NO_HYPHEN)
    yield EDGE.sub('',ss)
    yield html.unescape(ss).strip(PUNCT)
    yield ss.strip(PUNCT).replace('_',' ').strip()
def best(t,approved):
    # For every observed published rounded IPM, find the complete integer
    # raw denominator interval that reproduces that value.
    ep=defaultdict(int)
    for k,v in approved.items():
        n=t.get(k,0)
        if n>0 and v>0.0000005:
            micro=round(v*1_000_000)
            twice_count_scaled=n*2_000_000_000_000
            lo=twice_count_scaled//(2*micro+1)+1
            hi=twice_count_scaled//(2*micro-1)
            if lo<=hi:
                ep[lo]+=1; ep[hi+1]-=1
    maxc=c=0; span=[None,None]; prev=0
    for b in sorted(ep):
        if c>maxc:maxc=c; span=[prev,b-1]
        c+=ep[b]; prev=b
    return maxc,span

def run(lang,approved_path,out):
    expected=P[lang]
    approved_p=Path(approved_path)
    assert sha(approved_p.read_bytes())==expected[4]
    approved={k:n for obj in json.loads(approved_p.read_bytes()).values() for k,n in obj.items()}
    keys=set(approved); modes=[defaultdict(int) for _ in range(9)]
    f=Path(f'sorted.{lang}.lemma.unigrams.7z')
    assert sha(f.read_bytes())==expected[0]
    h=hashlib.sha256();rem=b'';total=cnt=0
    for chunk in member_bytes(f,f'sorted.{lang}.lemma.unigrams'):
        h.update(chunk); parts=(rem+chunk).split(b'\n');rem=parts.pop()
        for b in parts:
            n,sep,w=b.removesuffix(b'\r').partition(b'\t'); assert sep; n=int(n);cnt+=1;total+=n
            w=w.decode('latin1')
            if w.isascii() and w.isalpha():
                s=w.lower()
                if s in keys:
                    for m in modes:m[s]+=n
            else:
                for i,k in enumerate(propose(w)):
                    if k in keys:modes[i][k]+=n
    assert not rem.strip() and (h.hexdigest(),cnt,total)==expected[1:4]
    result=[]
    for i,m in enumerate(modes):
        n,it=best(m,approved)
        lo=it[0]
        if lo:
            misses=[(k,v,m.get(k,0),round(m.get(k,0)*1e6/lo,6)) for k,v in approved.items() if not ((2*round(v*1_000_000)-1)*lo <= m.get(k,0)*2_000_000_000_000 < (2*round(v*1_000_000)+1)*lo)]
        else:
            misses=[]
        result.append(dict(mode=i,reconciled_count=n,denominator_interval=it,not_matched=len(approved)-n,large_mismatches=misses[:16]))
    payload=dict(lang=lang,approved_rows=len(approved),modes=result,raw_body_sha256=expected[1],raw_original_rows=cnt,
                 mixed_candidate_normalization_not_asserted=True,not_a_lexical_frequency_replay=True)
    Path(out).write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True)+'\n')
    print(lang,[(r['mode'],r['reconciled_count'],r['denominator_interval']) for r in result],flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('lang',choices=P);a.add_argument('approved');a.add_argument('out');x=a.parse_args();run(x.lang,x.approved,x.out)

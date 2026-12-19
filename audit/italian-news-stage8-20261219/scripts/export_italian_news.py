#!/usr/bin/env python3
"""Deterministic Interal Stage 8 export. Python stdlib only. Never change the source TSV."""
from __future__ import annotations
import argparse, csv, hashlib, json, os, re, tempfile, unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path

NAME='italian_news.lemma.cleaned_ipm6.json'
ENCODING='utf-8'
ALL=('Leipzig','IlPost','Fanpage','total')
PIN_TABLE='db4de5b928a3cc03fca4f42e1739cc44949071856a6e6dad7e93f105388e9505'
PIN_R=(18034047,5681835,22217362,45933244)
PIN_N=(21569915,6778897,26313233,54662045)
PIN_ROWS=44309
HEADS=('lemma','upos',*(f'{s}_{v}' for s in ALL for v in ('count','ipm')),'pending_same_pos','decision','group')
NUM=re.compile(r'^(?:0|[1-9][0-9]*)$')
FIX=re.compile(r'^(?:0|[1-9][0-9]*)\.[0-9]{6}$')
POS=set('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PRON SCONJ VERB'.split())

def check(x,m):
 if not x: raise ValueError(m)
def hash_file(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read_tsv(p):
 with p.open('r',encoding=ENCODING,newline='') as f:
  r=csv.DictReader(f,delimiter='\t');cols=tuple(r.fieldnames or ()); rr=list(r)
 check(all(None not in x and not any(y is None for y in x.values()) for x in rr),f'malformed TSV {p.name}')
 return cols,rr

def uint(t):
 check(NUM.fullmatch(t) is not None, f'invalid nonnegative integer {t!r}')
 return int(t)

def rounded_ipm(n,N):
 u,r=divmod(n*10**12,N); v=u+(2*r>=N)
 return f'{v//10**6}.{v%10**6:06}'

def verify_inputs(archive,denominators):
 a,rows=read_tsv(archive); assert H(archive)==PIN_TABLE and a==HEADS and len(rows)==PIN_ROWS
 d,src=read_tsv(denominators); check(tuple(r['source'] for r in src)==ALL,'incorrect source order')
 N=tuple(uint(r['stage7_N']) for r in src); M=tuple(uint(r['stage7_selected']) for r in src)
 check(N==PIN_N and M==PIN_R and sum(N[:3])==N[-1] and sum(M[:3])==M[-1] and all(x>0 for x in N),'source values did not match the reviewed snapshot')
 found=set(); t=[0,0,0,0]; lem=[]; last=None; bypos=Counter(); hapax=0
 for r in rows:
  l,p=r['lemma'],r['upos'];check(l==unicodedata.normalize('NFC',l.strip().lower()) and bool(l) and l not in found and p in POS,f'invalid or duplicate headword: {l!r}/{p!r}'); found.add(l); bypos[p]+=1
  seq=[uint(r[f'{s}_count']) for s in ALL];check(sum(seq[:3])==seq[-1] and seq[-1]>0 and all(n<=d for n,d in zip(seq,N)),f'invalid counts for {l}: {seq}')
  hapax+=seq[-1]==1; now=(-seq[-1],l); check(last is None or now>last,f'unstable rank for {l}');last=now
  for i,s in enumerate(ALL):
   t[i]+=seq[i]; ipm=r[f'{s}_ipm'];check(FIX.fullmatch(ipm) and ipm==rounded_ipm(seq[i],N[i]),f'incorrect IPM for {s}/{l}: {ipm}')
  lem.append((l,r['total_ipm']))
 check(tuple(t)==M,'aggregate coverage regression')
 return lem,dict(rows=len(lem),IPM_cells_checked=4*len(lem),duplicate_normalized_heads=0,occurrences_by_source=dict(zip(ALL,M)),denominator_by_source=dict(zip(ALL,N)),upos_counts=dict(sorted(bypos.items())),hapax_preserved=hapax,minimum_observed_positive_count=1,no_frequency_cutoff=True,full_input_sha256=H(archive),denominator_input_sha256=H(denominators))
H=hash_file

def only_distinct(rows):
 out={}
 for k,v in rows:
  check(k not in out,f'duplicate JSON key {k!r}');out[k]=v
 return out

def verify_output(path,lem):
 data=json.loads(path.read_text(encoding=ENCODING),parse_float=Decimal,object_pairs_hook=only_distinct)
 check(isinstance(data,dict) and len(data)==len(lem),'row count/schema changed across JSON')
 result=[]
 for i,((k,r),(l,n)) in enumerate(zip(data.items(),lem),1):
  check(k==str(i) and isinstance(r,dict) and len(r)==1,f'nonsequential rank {k!r}')
  (s,v),=r.items()
  check(s==l and isinstance(v,Decimal) and v.as_tuple().exponent==-6 and str(format(v,'f'))==n and v>0,f'loss of precision/value {k} {s}: {v}')
  result.append((s,format(v,'f')))
 check(result==lem,'row-level JSON roundtrip failed')
 return {'schema':'ranked-object.{lemma:numeric-IPM}', 'ranks_exact':len(result),'lemma_values_lossless':True,'ipm_numeric_with_six_digits':True,'export_sha256':H(path),'bytes':path.stat().st_size}

def write(path,lem):
 path.parent.mkdir(parents=True,exist_ok=True)
 check(not path.exists(),f'refuse to overwrite {path.name}')
 with tempfile.NamedTemporaryFile(mode='w',encoding=ENCODING,newline='\n',dir=path.parent,delete=False) as f:
  tmp=Path(f.name)
  try:
   f.write('{\n'); n=len(lem)
   for i,(l,v) in enumerate(lem,1):f.write(f'  "{i}": {{{json.dumps(l,ensure_ascii=False)}: {v}}}'+(',' if i<n else '')+'\n')
   f.write('}\n');f.flush();os.fsync(f.fileno());res=verify_output(tmp,lem);tmp.replace(path);return res
  finally:
   if tmp.exists():tmp.unlink()

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('export','verify'));p.add_argument('full_tsv',type=Path);p.add_argument('denominators_tsv',type=Path);p.add_argument('ranked_json',type=Path);p.add_argument('--receipt',type=Path);v=p.parse_args()
 lem,counts=verify_inputs(v.full_tsv,v.denominators_tsv);roundtrip=write(v.ranked_json,lem) if v.mode=='export' else verify_output(v.ranked_json,lem)
 report={**counts,**roundtrip,'acceptance_test_rerun':False,'source_registry_changed':False}
 s=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
 if v.receipt:
  with v.receipt.open('x',encoding=ENCODING,newline='\n') as f:f.write(s)
 print(s,end='')
if __name__=='__main__':main()

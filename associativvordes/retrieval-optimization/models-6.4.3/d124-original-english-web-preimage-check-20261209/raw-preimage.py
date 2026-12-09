#!/usr/bin/env python3
"""Evaluate explicit ukWaC transform hypotheses; do not treat near parity as proof."""
import argparse,collections,decimal,hashlib,html,json,re,sys,unicodedata
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('raw','approved','code','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True;sys.path.insert(0,str(a.code.resolve()))
from read_public_7z import member_bytes
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawpin='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
appin='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert sha(a.raw)==rawpin and sha(a.approved)==appin
D=decimal.Decimal; den=1774340186; Q=10**12
approved={w:(int(v*10**6)*den+Q//2)//Q for row in json.loads(a.approved.read_bytes(),parse_float=D).values() for w,v in row.items()}
assert len(approved)==133124 and sum(approved.values())==den and min(approved.values())==100
targets={'fanac','fanacs','fan-ac','fan-acs','fannac','fannacs','anime','animes','animé','animés','animation','animations','undercurrent','undercurrents','under-current','under-currents'}
counts={k:collections.Counter() for k in ('lower','trim_edge','join_split','accent_fold','trim_accents','join_accents')}
records=collections.defaultdict(list); nraw=0; tsum=0; body=hashlib.sha256(); rest=b''
punct=" -_.!:,;!?‘’'\"‹›“”«»(){}[]/\\|"+chr(0)
strip_sep=re.compile(r"[-_.‘’' ]+")
def ascii_fold(x):return ''.join(c for c in unicodedata.normalize('NFKD',x) if ord(c)<128)
for b in member_bytes(a.raw):
 body.update(b); rs=(rest+b).split(b'\n');rest=rs.pop()
 for line in rs:
  raw,sep,wb=line.removesuffix(b'\r').partition(b'\t')
  if sep!=b'\t' or not raw.isdigit():raise ValueError(nraw)
  nraw+=1; q=int(raw);tsum+=q;w=wb.decode('latin1');v=w.lower()
  if '&' in v: e=html.unescape(v)
  else:e=v
  x=e.strip(punct)
  z=strip_sep.sub('',x) if not x.isalpha() else x
  if e.isascii():t=e;y=x;zz=z
  else:t=ascii_fold(e);y=t.strip(punct);zz=strip_sep.sub('',y)
  vals=(v,x,z,t,y,zz)
  for k,key in zip(counts,vals):
   if key in approved or key in targets:counts[k][key]+=q
  for key in set(vals)&targets:
   records[key].append([nraw,w,q,[k for k,u in zip(counts,vals) if u==key]])
assert not rest.strip() and (nraw,tsum,body.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
summary={}
for k,m in counts.items():
 eq=above=below=0
 for w,n in approved.items():
  q=m[w]; eq+=q==n;above+=q>n;below+=q<n
 assert eq+above+below==len(approved)
 summary[k]={'exact':eq,'raw_above':above,'raw_below':below}
out={'schema':'stage643-v181-d124-original-english-web-preimage-transform-tests/1','original_archive':rawpin,'approved':appin,
     'denominator':den,'raw_rows':nraw,'raw_total':tsum,'hypothesis_parity':summary,
     'target_aggregates':{k:{'approved_derived_n':approved.get(k),'hypothesis_raw_counts':{m:c[k] for m,c in counts.items()},'exact_contributors':records[k]} for k in sorted(targets)},
     'raw_to_approved_lineage_certified':False,'frequency_written':False,'strict_pruning_asserted':False}
assert all(v['exact']<len(approved) for v in summary.values())
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')

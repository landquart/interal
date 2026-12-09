"""Reproduce the two archived Russian WaCky/Sharoff outputs and exact POS buckets."""
import collections,re,json,lzma,zipfile,sys,hashlib
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
src,zip_in,approved,dst=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawsha=sha(src);arcsha=sha(zip_in);appsha=sha(approved)
assert (rawsha,arcsha,appsha)==('200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6','c427bab2c5971536e96cdf474e03c84073dee92fa151615bce39735e5eb959ee','3ef3d1d8240c41dd970bc0bbbad4783cfcc29d3ac37ca223223d7418ce988369')
tags=set('acimnpqrsv')
pat=re.compile(r'[а-яё]+(?:-[а-яё]+)*\Z')
counts=collections.Counter(); bytag=collections.Counter(); n=total=0
with lzma.open(src,'rt',encoding='utf-8') as f:
 for n,line in enumerate(f,1):
  r,k,*_=line.rstrip('\r\n').split('\t')
  q=int(k);total+=q
  w,sep,t=r.lower().rpartition('_')
  w=w.strip().replace('\xad','')
  if sep and t in tags and pat.fullmatch(w):counts[w]+=q;bytag[t]+=1
assert (n,total)==(493246,1581955656)
stem='ruwac.out.gz.lpos-clean2-biwt.cleaned_'
r={}
with zipfile.ZipFile(zip_in) as z:
 for k,th in [('all',1),('recommended_min100',100)]:
  real=z.read(stem+k+'_ipm6.json'); case={w:D(str(v)) for e in json.loads(real,parse_float=D).values() for w,v in e.items()}
  ls=[(w,n) for w,n in counts.items() if n>=th]
  den=sum(n for w,n in ls)
  p=sorted(ls,key=lambda x:(-x[1],x[0]))
  def ipm(n):return (D(n)*D(10**6)/D(den)).quantize(D('0.000001'),rounding=ROUND_HALF_UP)
  fresh=('{\n'+',\n'.join(f'  "{i}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n):.6f}\n  }}' for i,(w,n) in enumerate(p,1))+'\n}\n').encode()
  assert fresh==real
  diff={'missing':sorted(set(case)-set(counts))[:50], 'extras':[(w,c) for w,c in p if w not in case][:100], 'counts':[(w,str(v),counts[w]) for w,v in case.items() if ipm(counts[w])!=v][:100]}
  r[k]={'candidates':len(p),'expected':len(case),'denominator':den,'byte_parity':fresh==real,'replayed_sha':hashlib.sha256(fresh).hexdigest(),'historic_sha':hashlib.sha256(real).hexdigest(),'differences':diff}
  if k=='recommended_min100':assert real==approved.read_bytes()
dst.write_text(json.dumps({'schema':'stage643-ruwac-two-original-rank-replays/1','original_sha256':rawsha,'historic_bundle_sha256':arcsha,'approved_source_sha256':appsha,'typed_frequency_changed':False,'canonical_ranking_changed':False,'method':'UTF-8; valid source tags only; first raw frequency column; soft-hyphen removal; aggregate exact lemmas; cutoff and denominator per archived variant','raw_count':n,'raw_frequency':total,'kept_tag_rows':dict(bytag),'replays':r},ensure_ascii=False,indent=2,sort_keys=True)+'\n')

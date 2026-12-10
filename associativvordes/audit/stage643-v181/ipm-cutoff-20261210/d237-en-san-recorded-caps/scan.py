import json,sys,gzip,lzma,re,hashlib,unicodedata
from pathlib import Path
from collections import Counter
ROOT=Path(sys.argv[1]); mode=sys.argv[2]
F=ROOT/'interal641/repo/associativvordes/frequency lists/en'
DIR=ROOT/'interal643-continuation/associativvordes/retrieval-optimization/models-6.4.3'
sys.path.insert(0,str(DIR))
from read_public_7z import member_bytes
P={'insanity':'insanit[yi]','phytosanitary':'phytosanitar','sanitarian':'sanitarian','sanitarist':'sanitarist'}
def norm(s):return re.sub(r"[\s\-‐‑–—]","",unicodedata.normalize("NFC",s).casefold())
def hit(s):return tuple(w for w,k in P.items() if k.search(norm(s)))
P={w:re.compile(s) for w,s in P.items()}
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawroot=ROOT/'interal643-recovery-input/bnc-agent'
if mode=='dictionary':
 p=ROOT/'interal641/kaikki/en.gz'; assert h(p)=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
 out={w:[] for w in P}
 word=re.compile(rb'"word":\s*"([^"]+)"'); rough=re.compile(rb'insanit|sanitarian|sanitarist|phyto[- ]?sanitar',re.I)
 with gzip.open(p,'rb') as f:
  for n,b in enumerate(f,1):
   m=word.search(b)
   if not m or not rough.search(m[1]):continue
   j=json.loads(b); w=j.get('word','')
   if j['lang_code']!='en':continue
   for a in hit(w):
    out[a].append(dict(line=n,sha256=hashlib.sha256(b.rstrip(b'\n')).hexdigest(),word=w,pos=j.get('pos'),forms=sorted({x['form'] for x in j.get('forms',[])}),aliases=sorted({(k,x['word']) for s in j.get('senses',[]) for k in ('alt_of','form_of') for x in s.get(k,[])}),formation=j.get('etymology_text')))
 assert n==1499161
elif mode=='bnc':
 p=rawroot/'bnc-doc.num.xz'; assert h(p)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
 p1=rawroot/'en_lookup.gz'; assert h(p1)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
 with gzip.open(p1,'rt') as f:lp=json.load(f)
 out={a:Counter() for a in P}
 last=None
 with lzma.open(p,'rt') as f:
  for n,b in enumerate(f,1):
   w,count,d=b.split()
   if w!=last:
    keep=sorted(set(hit(w))|set(hit(lp.get(w,w))));last=w
   for a in keep:out[a][w]+=int(count)
 assert n==13183627
elif mode=='uk':
 assert h(DIR/'read_public_7z.py')=='f860bd80b7b639a1fc26c67bae310a8547bae82348e26e426a741336e6ed9988'
 p=Path(sys.argv[3]); assert h(p)=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
 q=F/'sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json';assert h(q)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
 a={w:v for y in json.loads(q.read_text()).values() for w,v in y.items()}
 m=re.compile(rb'insanit|sanitarian|sanitarist|phyto[- ]?sanitar',re.I)
 out={q:Counter() for q in P}
 matches=Counter(); exact=Counter(); ctr=['table','from','example','tooth','antiquarianism','autochthonous','sanitary','sanity','insanity','phytosanitary']
 tot=n=0;r=b''; hh=hashlib.sha256()
 for b in member_bytes(p):
  hh.update(b); L=(r+b).split(b'\n');r=L.pop()
  for x in L:
   ns,sep,w=x.rstrip(b'\r').partition(b'\t'); k=int(ns);n+=1;tot+=k
   s=w.decode('latin1')
   if s.lower() in a:matches[s.lower()]+=k
   if s in a:exact[s]+=k
   if m.search(w):
    for wd in hit(s):out[wd][s]+=k
 assert not r.strip() and (n,tot,hh.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb')
 def closest_shared_den(c):
  # Integer denominator intervals sufficient to reproduce six-decimal ROUND_HALF_UP.
  events=Counter()
  for w,y in a.items():
   ipm=int(round(y*10**6)); k=c[w]
   if not ipm or not k:continue
   lo=(2*k*10**12)//(2*ipm+1)+1; hi=(2*k*10**12)//(2*ipm-1)
   if hi>=lo:events[lo]+=1; events[hi+1]-=1
  depth=best=first=0
  for x,i in sorted(events.items()):
   depth+=i
   if depth>best:first,best=x,depth
  return {'agrees':best,'one_optimal_integer_denominator':first,'approved_rows':len(a)}
 out={'scope_diagnostic_only':out,'best_common_integer_denominator':{'casefold':closest_shared_den(matches),'lowercase_literal':closest_shared_den(exact)},'raw_total_count':tot,'raw_member_sha256':hh.hexdigest(),'sample_controls':{w:{'casefold_count':matches[w],'all_lowercase_literal_count':exact[w],'approved_ipm':a[w],'implied_casefold_den':matches[w]*1e6/a[w],'implied_exact_den':exact[w]*1e6/a[w]} for w in ctr}, 'common_positive_counts':sum(v>0 for v in matches.values()),'native_total_denominator_agreements':sum(round(matches[w]*1e6/tot,6)==v for w,v in a.items()),'approved_rows':len(a),'minimum_approved_IPM':min(a.values()),'native_total_denominator_exact_agreements':sum(round(exact[w]*1e6/tot,6)==v for w,v in a.items())}
else:raise ValueError(mode)
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))

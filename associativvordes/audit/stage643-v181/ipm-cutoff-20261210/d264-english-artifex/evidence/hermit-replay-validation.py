"""Diagnose the historical English subtitle producer without replacing the approved lists."""
from collections import Counter
import gzip,hashlib,json,sys,unicodedata,re
from pathlib import Path
src,ap,look=map(Path,sys.argv[1:]);lk=json.load(gzip.open(look,'rt'))
bad=set("0123456789._/@\\|=+*#[]{}<>~^`$%&;:,!?()\"“”«»")
def valid(w):return len(w)<=45 and w.isalpha() and not any(q in bad for q in w)
def lookup(p):
 v=lk.get(p) or p
 if isinstance(v,(list,tuple)):v=v[0] if v else p
 v=v.lower().strip()
 return v if valid(v) else p
def f(w):
 q=w.lower().strip()
 # Fixed candidates: no tuned token-specific edits.
 return (q,unicodedata.normalize("NFC",q),unicodedata.normalize("NFKC",q),q.strip("'’"),unicodedata.normalize('NFKC',q).strip("'’"),
        q.strip(".\""+"'’"),unicodedata.normalize('NFKC',q).strip(".\""+"'’"))
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
M=1000000000000
out={}
for year,den in [(2016,534751689),(2018,690871569)]:
 name=f'hermit_{year}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
 approved={w:round(v*den/1000000) for z in json.loads((ap/name).read_bytes()).values() for w,v in z.items()}
 A=[Counter() for _ in range(7)];matches=[Counter() for _ in range(7)]
 target={'artificial','artificials','invention','jurisdiction','spectrum'}
 for i,line in enumerate((src/f'{year}.txt').open('rb'),1):
  w,c=line.decode('utf-8').strip().rsplit(' ',1); c=int(c)
  vals=f(w)
  for n,s in enumerate(vals):
   if valid(s):
    v=lookup(s);A[n][v]+=c
    if v in target:matches[n][(v,w)]+=c
 out[year]=dict(original=h(src/f'{year}.txt'),display=h(ap/name),rows=i,heads={w:approved.get(w) for w in target},candidates=[dict(valid_tokens=sum(a.values()),hits=sum(a[w]==c for w,c in approved.items()),errors=sum(a[w]!=c for w,c in approved.items()),target={w:a[w] for w in target},witnesses=[[x,y,n] for (x,y),n in sorted(r.items())]) for a,r in zip(A,matches)])
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))

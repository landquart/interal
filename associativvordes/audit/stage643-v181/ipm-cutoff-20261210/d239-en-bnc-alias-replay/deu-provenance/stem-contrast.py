import collections,hashlib,json,re,sys,tarfile,unicodedata
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
raw,ap,wh=map(Path,sys.argv[1:])
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins=list(map(h,(raw,ap,wh)))
assert pins==['ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505','ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a','6cd7b3897da8d6c9ffb968a6781fa6532dce9c3618a4b127d920dab764a19064']
sys.path.insert(0,str(wh))
import snowballstemmer
g=snowballstemmer.stemmer('german')
def n(w):return unicodedata.normalize('NFC',w).lower()
B=collections.Counter()
with tarfile.open(raw,'r|gz') as f:
 for a in f:
  if a.name!='deu_mixed-typical_2011_1M/deu_mixed-typical_2011_1M-words.txt':continue
  for line in f.extractfile(a):
   _,w,q=line.decode().rstrip('\n').split('\t');z=n(w)
   if all(x.isalpha() for x in z.split('-')):B[z]+=int(q)
  break
A={w:int((D(v)*6434732/10**6).quantize(D('1'),rounding=ROUND_HALF_UP)) for row in json.load(open(ap),parse_float=D).values() for w,v in row.items()}
M=collections.defaultdict(collections.Counter)
def stemone(w,ss,m,crit):
 return next((w[:-len(s)] for s in ss if w.endswith(s) and len(w)-len(s)>=m and crit(w[:-len(s)])),w)
S1=('ern','em','er','en','es','e','n','s')
S2=('ern','em','er','en','es','est','st','e','n','s')
for w,a in B.items():
 x=g.stemWord(w);M['Snowball_3.0.1'][x]+=a; M['Snowball_3.0.1_restricted_to_attested'][x if x in B else w]+=a
 for i,S in enumerate((S1,S2),1):
  for m in (3,4,5):
   M[f'toy_single_pass_attested_{i}_m{m}'][stemone(w,S,m,lambda k:k in B)]+=a
sample={k:{'approved':A.get(k,0),'raw':B[k],**{m:c[k] for m,c in M.items()}} for k in ['allerdings','allerding','besonders','besonder','besond','heute','heut','wurde','wurd','wird','werden','werd','groß','gross','sein','haben','schön','schon','zeigt','zeig']}
print(json.dumps({'pins':pins,'sample':sample,'attempts':{k:{'mass':sum(v.values()),'output_rows':len(v),'missing':sum(w not in v for w in A),'exact_rows':sum(v[w]==a for w,a in A.items()),'extra':sum(w not in A for w in v),'L1_tokens':sum(abs(A.get(w,0)-v[w]) for w in set(A)|set(v))} for k,v in M.items()},'historical_producer_identified':False,'not_a_reconstruction_or_IPM_authority':True},ensure_ascii=False,indent=2,sort_keys=True))

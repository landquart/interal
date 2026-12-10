import gzip,tarfile,sys,json,collections,unicodedata,re,hashlib
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
raw,frequency,lookup=map(Path,sys.argv[1:])
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins=list(map(h,(raw,frequency,lookup)))
assert pins==['ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505','ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a','0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884']
G=json.load(gzip.open(lookup,'rt')); A={}
for v in json.load(open(frequency),parse_float=D).values():
 for w,ipm in v.items(): A[w]=int((D(ipm)*6434732/10**6).quantize(D('1'),rounding=ROUND_HALF_UP))
B=collections.Counter();R=collections.defaultdict(list);mem='deu_mixed-typical_2011_1M/deu_mixed-typical_2011_1M-words.txt'
def n(t):return unicodedata.normalize('NFC',t)
def good(w):return all(s.isalpha() for s in w.split('-'))
C=collections.defaultdict(collections.Counter)
with tarfile.open(raw,'r|gz') as f:
 for a in f:
  if a.name!=mem: continue
  for line in f.extractfile(a):
   i,w,ct=line.decode().rstrip('\n').split('\t'); k=n(w); count=int(ct); l=k.lower()
   if not good(l):continue
   B[l]+=count;R[l].append([i,k,count])
   for name,x in (('native_spacy_case_sensitive_lookup',G.get(k,k)),('native_spacy_lower_before_lookup',G.get(l,l)),('fallback_native_lookup',G.get(k,G.get(l,k))),('lookup_capitalize_fallback',G.get(k,G.get(l.capitalize(),k))),('literal_passthrough',l)):
    z=n(x).lower()
    if good(z):C[name][z]+=count
  break
expect="""die der sein das in werden ein den eine sie auf haben es und mit werd für von des auch sich im er nicht dies dem an zu wir bei aus einen ich am nach noch um einer kein aber ist sind war waren bist bin seid gewesen seie hat hatte hatten hattet hast habt hätte hätten gehabt wird wurden wurdest werde werde werden wurde wärest wäre wären wirst würdest würde würden wirds zeigt zeigen zeigte aufzeigen aufzeigt gezeigt schaut schauen geschaut mein meinem meinem Haus haus Häuser häuser häusern faust fäuste fäusten stattfinden findet fand stattgefunden gut bessere bester bestens guten gute gutes guter gutem größere größer großen grosse gross groß größten Land länder Händeln hand hände händen"""
focus={}
for w in dict.fromkeys(expect.lower().split()):
 focus[w]={'approved_count':A.get(w,0),'raw_count':B[w],'raw_rows':R.get(w,[]),'lookup_variants':{k:G[k] for k in {w,w.capitalize(),w.upper()}&G.keys()}}
T={}
for name,m in C.items():
 T[name]=dict(rows=len(m),mass=sum(m.values()), exactly_matching_output_rows=sum(m[w]==v for w,v in A.items()),missing_output_rows=sum(w not in m for w in A),extra_output_rows=sum(w not in A for w in m),total_token_L1=sum(abs(A.get(w,0)-m[w]) for w in set(A)|set(m)),focus={w:m[w] for w in focus})
S=[(k,A.get(k,0),B[k],A.get(k,0)-B[k]) for k in set(A)|set(B)]
print(json.dumps({'pins':pins,'focus':focus,'competing_transforms':T,'positive_deltas':sorted((r for r in S if r[-1]>0),key=lambda r:(-r[-1],r[0]))[:110],'negative_deltas':sorted((r for r in S if r[-1]<0),key=lambda r:(r[-1],r[0]))[:110]},ensure_ascii=False,indent=2,sort_keys=True))

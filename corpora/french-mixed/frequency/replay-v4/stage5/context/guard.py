from pathlib import Path
import json,re,unicodedata as U
def fold(s):return U.normalize('NFC',s.lower().replace("’","'")) if isinstance(s,str) else ''
def keys(p,s,n):
 if p and n:yield ('LR',p,s,n)
 if p and p!='#EOS':yield ('L',p,s)
 if n and n!='#BOS':yield ('R',s,n)
class Context:
 def __init__(self,path):
  d=json.loads(Path(path).read_bytes()); self.r=d['rules']
 def predict(self,p,s,n):
  m=[(k,self.r['|'.join(k)]) for k in keys(p,s,n) if '|' not in ''.join(k) and '|'.join(k) in self.r]
  unique={tuple(v[0]) for _,v in m}
  if len(unique)!=1:return None
  return tuple(m[0][1][0]),m[0][0][0]
 def admit(self,sen,i,j):
  if j: return None
  def w(k):
   if not 0<=k<len(sen):return None
   a,b,ws=sen[k]
   if len(ws)!=1:return None
   x=ws[0]
   return x if isinstance(a,int) and isinstance(b,int) and a<b and x[4]==a and x[5]==b else None
  x=w(i)
  if not x or not x[0] or not x[1] or x[2] in ('X','PUNCT','SYM'):return None
  if x[0]!=U.normalize('NFC',x[0]) or (x[0]!=x[0].lower() and not(i==0 and x[0]==x[0].capitalize())):return None
  if any(k in (x[3] or '') for k in ('Typo=Yes','Abbr=Yes','Foreign=Yes')):return None
  a,b=w(i-1),w(i+1)
  p='#BOS' if i==0 else fold(a[0]) if a else ''
  n='#EOS' if i==len(sen)-1 else fold(b[0]) if b else ''
  out=self.predict(p,fold(x[0]),n)
  return 'FRCTX-R3-'+out[1] if out and out[0]==(fold(x[1]),x[2]) else None
def load(path):return Context(path)

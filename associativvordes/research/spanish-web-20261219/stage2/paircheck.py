from stream import *
import subprocess
pairs=[list(map(int,l.split())) for l in open('pairs.tsv')]
wanted={i for row in pairs for i in row[:3]}
data={};n=0
for src in sources('full'):
 with z.open(src+'.tokens.zst','rb') as f:
  for line in io.BufferedReader(f):
   if n in wanted:
    tok=line.rstrip(b'\n').split(b' ',1)[1]
    w=tok.split();data[n]=(tok,set(zip(w,w[1:],w[2:],w[3:],w[4:])))
   n+=1
assert n==int(open('nearlog').read().split()[0])
c=C()
for i,j,p,o,a,b in pairs:
 x,A=data[i];y,B=data[j]
 if o<0:assert x==y;c['normalized']+=1
 else:
  assert (len(A),len(B),len(A&B))==(a,b,o)
  if len(A&B)/len(A|B)>=.8:c['jaccard']+=1
  else:
   assert len(A&B)/len(A)>=.94 and len(A)/len(B)>=.65
   c['contained']+=1
print(n,len(pairs),c)

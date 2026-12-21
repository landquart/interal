import os,sys,hashlib,time,json,pathlib,collections,re,resource,difflib
p=pathlib.Path(__file__).parent
def read(q):
 frames=collections.defaultdict(list)
 for b in re.split(r'\n\s*\n',q.read_text().strip()):
  lines=b.splitlines(); rows=[l.split('\t') for l in lines if l and not l.startswith('#')]
  ws=[r for r in rows if r[0].isdigit()]
  if not ws: continue
  sid=next((l.split(' = ',1)[1] for l in lines if l.startswith('# sent_id = ')),str(len(frames)))
  natural=next((l.split(' = ',1)[1] for l in lines if l.startswith('# text = ')),None)
  rid={int(r[0]):r for r in ws}; group={int(r[0].split('-')[0]):r for r in rows if '-' in r[0]}; skip=0; raw=''; ti=0; keys={}; tok=set()
  for i,r in rid.items():
   if i<=skip: continue
   h=group.get(i,r); end=int(h[0].split('-')[-1]); skip=end
   z=len(h[1]); tok.add((ti,ti+z)); raw+=h[1]+('' if 'SpaceAfter=No' in h[9] else ' ')
   for j in range(i,end+1): keys[(ti,ti+z,j-i,rid[j][1])]=rid[j]
   ti+=z
  raw=raw.rstrip(); raw=natural if natural and ''.join(natural.split())==''.join(raw.split()) else raw
  band=0 if len(ws)<=12 else 1 if len(ws)<=25 else 2
  frames[band].append((hashlib.sha256((q.stem+'|'+sid).encode()).hexdigest(),ws,raw,tok,keys))
 return [d for v in frames.values() for d in sorted(v,key=lambda a:a[0])[:25]]
def scores(rows, guesses):
 out=collections.Counter()
 for gold,pred in zip(rows,guesses):
  for key,r in gold.items():
   if r[3] in ('PUNCT','SYM','_'):continue
   a=pred.get(key,('_','_')); out['N']+=1;out['aligned']+=key in pred
   if r[2]!='_':
    out['L_N']+=1;out['L']+=a[0]==r[2];out['joint']+=a==tuple(r[2:4])
   out['P']+=a[1]==r[3]
 return dict(out)
def paired(gs,a,b):
 out=collections.Counter()
 for g,x,y in zip(gs,a,b):
  for k,r in g.items():
   if r[3] in ('PUNCT','SYM','_'):continue
   old=x.get(k,('_','_')); new=y.get(k,('_','_'))
   for i,n in enumerate('LP'):
    if r[2+i]=='_' or (old[i]==r[2+i])==(new[i]==r[2+i]):continue
    out[n+('_fix' if new[i]==r[2+i] else '_reg')]+=1
 return dict(out)

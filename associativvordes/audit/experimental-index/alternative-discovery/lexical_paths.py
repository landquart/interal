#!/usr/bin/env python3
"""Independent exact-lexical-slot multi-hop derivation graph. Never jump between synonyms or use semantic hypernyms.
A path is a proposal, not proof of admissibility, root boundary, or primary profile.
"""
import collections,sqlite3,gzip,json,sys,pathlib,time,hashlib,random
from probe import parse_wn
from morphological import norm

def generate(wn):
 now=time.monotonic();S,M,exc=parse_wn(wn);G=collections.defaultdict(dict)
 for s,(ws,_,ps) in S.items():
  for rel,t,pair in ps:
   if rel not in ('+','\\') or t not in S or pair=='0000':continue
   i,j=int(pair[:2],16)-1,int(pair[2:],16)-1
   if not(0<=i<len(ws) and 0<=j<len(S[t][0])):continue
   n=(s,i);v=(t,j);G[n][v]=rel;G[v][n]=rel
 R={2:{},3:{}}
 for n in sorted(G):
  s,i=n;sw=S[s][0][i];seen={n}|set(G[n]);f={v:(n,v) for v in G[n]}
  for depth in (2,3):
   nxt={}
   for v,path in sorted(f.items()):
    for t in sorted(G[v]):
     if t in seen or t in nxt:continue
     nxt[t]=path+(t,)
   seen|=set(nxt);f=nxt
   for t,pth in nxt.items():
    tid,j=t
    if tid[-1] not in 'nv' or tid==s or S[tid][0][j]==sw:continue
    key=(tid,sw,s,i)
    R[depth].setdefault(key,[tid,sw,s,i,[list(x) for x in pth]])
 out={str(k):sorted(v.values()) for k,v in sorted(R.items())};return out,S,round(time.monotonic()-now,3),sum(len(v) for v in G.values())
def evaluate(D,O,R):
 c=sqlite3.connect('file:'+str(D/'recovered-r78-final.sqlite')+'?mode=ro',uri=True);G={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};old={f for f,v in G.items() if v};roots=dict(c.execute('select native_family,root from reference140_family'));W=collections.defaultdict(set)
 for f,w in c.execute("select native_family,word from reference140_member where lang='en' and source_role in ('representative','member')"):W[norm(w)].add(f)
 for f,root,m,t,refs,ds in json.load(open(D/'r79-frozen-holdout-extension.json')):G[f].add(t)
 prev=set(json.load(open(D/'r79-extended-benchmark.json'))['witnesses']);prev.update(json.load(open(O/'benchmark.json'))['stats']['lexical_derivation']['witnesses']);prev.update(json.load(open(O/'national-benchmark.json'))['stats']['pointer_and_national_morph']['witnesses'])
 allm={};stats={}
 for kind,rows in R.items():
  m={}
  for row in rows:
   t,w=row[:2]
   for f in W[w]:
    if t in G.get(f,set()):m.setdefault(f,row)
  stats[kind]={'match':len(m),'novel':len(set(m)-prev),'novel_old':len(old&set(m)-prev),'new_witnesses':{roots[f]:m[f] for f in sorted(set(m)-prev)},'witnesses':m};allm.update(m)
 return {'prior':len(prev),'prior_old':len(old&prev),'union':len(prev|allm.keys()),'union_old':len(old&(prev|allm.keys())),'delta':len(set(allm)-prev),'stats':stats}
def main():
 import argparse;p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--out',required=True);a=p.parse_args();D=pathlib.Path(a.sources);O=pathlib.Path(a.out);R,S,secs,edges=generate(D/'wordnet.zip');r=evaluate(D,O,R);r['generation_counts']={k:len(v) for k,v in R.items()};r['edges']=edges;r['seconds']=secs;packed=gzip.compress(json.dumps(R,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0);(O/'paths-pool.local.json.gz').write_bytes(packed);r['pool_sha256']=hashlib.sha256(packed).hexdigest();(O/'paths-benchmark.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in r.items() if k!='stats'});print({k:{a:b for a,b in v.items() if a!='witnesses'} for k,v in r['stats'].items()})
 rng=random.Random(137);samples={}
 for k,rows in R.items():samples[k]=[{'route':row,'definitions':[(S[s][0][i],S[s][1]) for s,i in row[-1]]} for row in rng.sample(rows,min(20,len(rows)))]
 (O/'paths-sample.private.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()

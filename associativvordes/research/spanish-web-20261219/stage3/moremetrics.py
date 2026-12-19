from score import *
import numpy as np
counts=table('slices','model slice n matched lemma pos joint pct')
paired=table('paired','model comparator n_sentences diff_pp lower95 upper95')
totals={}
for m in models:
 if not Path('out/'+m+'.Ancora.json').exists():continue
 s=defaultdict(Counter);vals=[]
 for db in dbs[2:]:
  gg=[tokens(b) for b in blocks(db)]
  freq=Counter(norm(r[1]) for g in gg for r in g)
  for b,g,pred in zip(blocks(db),gg,read(m,db),strict=True):
   idx={}
   for r in b.splitlines():
    f=r.split('\t')
    if re.fullmatch('[0-9]+-[0-9]+',f[0]):
     x,y=map(int,f[0].split('-'))
     for a in range(x,y+1):idx[a]='contraction' if norm(f[1]) in ('al','del') else 'other_mwt'
   seq=difflib.SequenceMatcher(None,[norm(r[1]) for r in g],[norm(r[0]) for r in pred],autojunk=False)
   match={x+i:y+i for x,y,n in seq.get_matching_blocks() for i in range(n)}
   n=joint=0
   for i,(ident,w,l,t) in enumerate(g):
    if t in ('PUNCT','SYM') or l=='_':continue
    a=i in match;p,q=(norm(pred[match[i]][1]),pred[match[i]][2]) if a else ('','')
    l=norm(l);v=(l,t)==(p,q);n+=1;joint+=v
    groups=[idx.get(int(ident),'single')]
    if t in ('NOUN','ADV','ADJ','VERB') and freq[norm(w)]==1:groups.append('rare_form')
    if a:groups.append('aligned')
    for k in groups:s[k].update(n=1,match=int(a),l=int(l==p),t=int(t==q),joint=int(v))
   vals.append([n,joint])
 for k,c in s.items():counts([m,k,*[c[a] for a in ('n','match','l','t','joint')],round(100*c['joint']/c['n'],4)])
 totals[m]=np.array(vals)
for a in totals:
 if a=='stanza_nocharlm':continue
 b='stanza_nocharlm'
 rng=np.random.default_rng(763)
 n=totals[b][:,0];d=totals[a][:,1]-totals[b][:,1];samples=[]
 for _ in range(50):
  i=rng.integers(len(n),size=(100,len(n)))
  samples.extend(100*d[i].sum(axis=1)/n[i].sum(axis=1))
 paired([a,b,len(n),round(100*d.sum()/n.sum(),4),*np.round(np.quantile(samples,[.025,.975]),4)])

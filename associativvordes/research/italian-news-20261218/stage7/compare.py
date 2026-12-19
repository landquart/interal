import csv,collections
tags=dict(zip('NPDRCAJOVM','NOUN ADP DET ADV CCONJ AUX ADJ PRON VERB NUM'.split()))
c=collections.Counter()
for n,(row,g) in enumerate(zip(csv.reader(open('test.tsv'),delimiter='\t'),open('gold.txt').read().split(),strict=True),1):
 i,a,j,ctx,w,l,t=row
 for field,x,y in [('lemma',l,g[:-1]),('upos',t,tags[g[-1]])]:
  if x!=y:print(n,i,w,field,x,y);c[i[0],field]+=1
print(c)
assert n==180
for field in ('lemma','upos'):
 errors=sum(c[s,field] for s in 'LIF')
 print(field,n-errors,n,(n-errors)/n)

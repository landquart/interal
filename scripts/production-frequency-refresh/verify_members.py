import gzip,json,sys,os,pathlib
P=pathlib.Path;l=sys.argv[1];root=P(os.environ.get('GITHUB_WORKSPACE') or os.environ['INTERAL_REPO'])/'associativvordes'
profiles=[None]*json.load(open(l+'.receipt.json'))['total']
for line in open(l+'.profiles.ndjson'):
 i,w,values,s,lo,hi=json.loads(line);profiles[i]=[w,values,s,lo,hi]
count=0
for src in sorted((root/'family-index-v5/members'/l).glob('*.json.gz')):
 old=json.load(gzip.open(src));new=json.load(gzip.open(P('staged/family-index-v5/members')/l/src.name));assert list(old)==list(new)
 for fam,a in old.items():
  b=new[fam];assert len(a)==len(b)
  for r,t in zip(a,b):
   id,vals,s,lo,hi=t.pop('fp30');assert profiles[id]==[r['normalized'],vals,s,lo,hi]
   for k in ('frequency_score','category_breakdown','sources'):r.pop(k,None)
   assert r==t;count+=1
assert count==json.load(open(l+'.members-receipt.json'))['members'];print(l,count,'structural rows and profile joins verified')

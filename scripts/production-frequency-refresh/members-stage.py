import os
R=os.environ.get('GITHUB_WORKSPACE') or os.environ['INTERAL_REPO']
import hashlib,gzip,json,pathlib,sys
P=pathlib.Path
orig=P(R)/'associativvordes/family-index-v5/members'
for l in sys.argv[1:]:
 ids={}
 for line in open(l+'.profiles.ndjson'):
  i,w,values,score,lo,hi=json.loads(line);ids.setdefault(w,[i,values,score,lo,hi])
 out=P('staged/family-index-v5/members')/l;out.mkdir(exist_ok=True,parents=True)
 counts=[0,0,0];sample=[]
 for p in sorted((orig/l).glob('*.json.gz')):
  d=json.load(gzip.open(p))
  for fam,rows in d.items():
   for row in rows:
    counts[0]+=1
    i=ids.get(row['normalized'])
    if i is None:
     counts[2]+=1
     if len(sample)<10:sample.append([fam,row['word'],row['normalized']])
     continue
    for field in ('frequency_score','category_breakdown','sources'):row.pop(field,None)
    row['fp30']=i;counts[1]+=1
  raw=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
  (out/p.name).write_bytes(gzip.compress(raw,compresslevel=4,mtime=0))
 print(l,counts,sample,flush=True)
 open(l+'.members-receipt.json','w').write(json.dumps({'members':counts[0],'lookup':counts[1],'unmatched':counts[2],'examples':sample},ensure_ascii=False))

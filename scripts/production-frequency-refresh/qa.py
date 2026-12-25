import os
R=os.environ.get('GITHUB_WORKSPACE') or os.environ['INTERAL_REPO']
import pathlib,json,sys,gzip,math,unicodedata as u,hashlib
P=pathlib.Path;l=sys.argv[1];orig=P(R)/'associativvordes';out=P('staged/search-index');m=json.load(open(out/l/'staging-manifest.json'));r=json.load(open(l+'.receipt.json'));assert r['missing']==0
def norm(w):return u.normalize('NFC',w.strip().lower())
new={}
for b in m['entry_blocks']:
 if b['first_id']+b['entries']<=r['old']: continue
 for i,x in enumerate(json.load(open(out/b['file']))['entries'],b['first_id']):
  if i>=r['old']:new[x[1] or norm(x[0])]=None
for s in m['sources']:
 f=orig/'frequency lists'/l/s['file'];d=json.load(open(f))
 for k,rec in (d.items() if isinstance(d,dict) else []):
  if not isinstance(rec,dict) or not k.isdigit() or int(k)<=0:continue
  for w,v in rec.items():
   if not isinstance(v,(int,float)) or v<=0:continue
   n=norm(w)
   if n in new and (new[n] is None or int(k)<new[n][0]):new[n]=(int(k),w)
seen=0;case=0
for b in m['entry_blocks']:
 p=out/b['file'];d=json.load(open(p));assert b['first_id']==seen==d['first_id'] and len(d['entries'])==b['entries']
 for x in d['entries']:
  if seen>=r['old']:
   key=x[1] or norm(x[0]);rank,word=new[key] or (None,x[0]);case+=word!=key;x[0]=word;x[3]=rank
  assert x[5] and 0<=x[6][0]<=x[6][1]<=100.0000000001 and (x[4] is None or abs(x[4]-x[6][0])<1e-9 and abs(x[4]-x[6][1])<1e-9)
  seen+=1
 if seen>r['old']:p.write_text(json.dumps(d,separators=(',',':'),ensure_ascii=False)+'\n')
assert seen==r['total']==r['old']+len(new)
md={'checked':seen,'new':len(new),'restored_case':case,'rank_not_numeric':sum(v is None for v in new.values())}
print(l,md,flush=True);open(l+'.qa.json','w').write(json.dumps(md))

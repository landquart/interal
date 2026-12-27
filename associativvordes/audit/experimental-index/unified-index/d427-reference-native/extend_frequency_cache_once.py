"""One pass over exact pinned project sources for NEW national keys only; reuse every previously measured key unchanged."""
from pathlib import Path
import json,gzip,hashlib,time,sys,sqlite3,collections,unicodedata
from prepare_shared_candidate_inputs import key,pack
def extend(db,wordfile,pins,base,extra,out):
 start=time.monotonic();c=sqlite3.connect(db);old={v[0] for v in c.execute('select key_id from national_primary_frequency_cache')};words=json.loads(gzip.decompress(Path(wordfile).read_bytes()));wanted={l:{unicodedata.normalize('NFC',w).lower():key(l,w) for w in vs if key(l,w) not in old} for l,vs in words.items()};pins=json.load(open(pins));hits=collections.defaultdict(list);n=0;files=0
 for ix,r in enumerate(pins['files']):
  l,f=r['language'],r['file'];p=next(q for q in (Path(base)/l/f,Path(extra)/f) if q.exists());b=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob'];data=json.loads(b);del b
  for rank,g in data.items():
   for w,v in g.items():
    k=wanted[l].get(unicodedata.normalize('NFC',w).lower())
    if k and float(v)>0:hits[k].append([ix,int(rank),float(v)]);n+=1
  files+=1;del data
 rows=[]
 for l,ws in wanted.items():
  for k in sorted(set(ws.values())):
   hs=hits[k];rows.append([k,l,sum(1<<j for j in {z[0] for z in hs}),max((z[2] for z in hs),default=None)])
 a=set(key(l,w) for l,ws in words.items() for w in ws);assert len(a)==len(a&old)+len(rows)
 o=dict(rows=sorted(rows),sources=files,observations=n,reused=len(a&old),distinct_requested=len(a));Path(out).write_bytes(pack(o));print({k:v if k!='rows' else len(v) for k,v in o.items()},round(time.monotonic()-start,3))
if __name__=='__main__':extend(*sys.argv[1:])

"""One exact inventory traversal for exploratory case operands; absences, POS and meanings are never zero/accepted facts."""
import json,gzip,sys,pathlib,hashlib,unicodedata,time
sha=lambda v:hashlib.sha1(b'blob '+str(len(v)).encode()+b'\0'+v).hexdigest()
def run(terms,base,extra,out):
 start=time.monotonic();base=pathlib.Path(base);extra=pathlib.Path(extra);T=json.load(open(terms));ranks=json.load(gzip.open('r75-checked-ranks.json.gz'));o=[]
 for r in ranks['files']:
  l,f=r['language'],r['file'];p=next(x for x in (base/l/f,extra/f) if x.exists());bb=p.read_bytes();assert sha(bb)==r['git_blob'];d=json.loads(bb);del bb
  norm=lambda x:unicodedata.normalize('NFC',x).lower()
  wanted={norm(w) for w in T[l]};found={}
  for rank,g in d.items():
   for w,v in g.items():
    if norm(w) in wanted:found.setdefault(norm(w),[]).append([int(rank),w,float(v)])
  o.append(dict(language=l,file=f,git_blob=r['git_blob'],hits=found,rows=len(d)));del d
 verified=hashlib.sha256(json.dumps({l:sorted(set(unicodedata.normalize("NFC",w).lower() for w in ws)) for l,ws in T.items()},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 packed=gzip.compress(json.dumps(dict(commit=ranks['commit'],files=o,verified_requested_sha256=verified),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0);pathlib.Path(out).write_bytes(packed);print(len(o),len(packed),hashlib.sha256(packed).hexdigest(),round(time.monotonic()-start,3))
if __name__=='__main__':run(*sys.argv[1:])

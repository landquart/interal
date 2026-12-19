import orjson as j,zstandard as z,hashlib,io,os
from pathlib import Path
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,b):
 tmp=Path(str(p)+'.tmp');tmp.write_bytes(b);tmp.replace(p)
def chunk(i,part,rows,n):
 raw=b'\n'.join(rows)+b'\n'
 data=z.ZstdCompressor(level=1).compress(raw)
 save(f'inputs/{i:05}.zst',data)
 return [part,hashlib.sha256(data).hexdigest(),len(rows),n]
if __name__=='__main__':
 items=[];ids=set();total=0
 for part,line in enumerate(open('corpus.sha256'),1):
  h,p=line.split();assert sha(p)==h
  with z.open(p,'rb') as f:
   n=0;rows=[]
   for line in io.BufferedReader(f):
    r=j.loads(line);assert r['id'] not in ids
    ids.add(r['id']);n+=r['words'];total+=r['words']
    rows.append(j.dumps([r['id'],r['text']]))
    if n>=20000:
     items.append(chunk(len(items),part,rows,n));rows=[];n=0
   if rows:items.append(chunk(len(items),part,rows,n))
  print(part,len(items),len(ids),total,flush=True)
 assert len(ids)==518404 and total==257114947
 save('manifest.json',j.dumps(items))

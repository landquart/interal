from ranges import *
import tempfile,pyarrow.parquet as pq
def docs(i):
 with tempfile.TemporaryFile() as f:
  f.write(b'PAR1');d=Path(f'm{i}').read_bytes();f.seek(src[i]['size']-len(d));f.write(d)
  groups=[]
  for _,a,b,name in chunks(i):
   data=Path(name).read_bytes();assert len(data)==b-a;f.seek(a);f.write(data)
   _,p,k=name.split('_');groups.extend(range(int(p),int(p)+int(k)))
  f.flush();pf=pq.ParquetFile(f)
  for g in groups:
   for j,r in enumerate(pf.read_row_group(g,columns=['id','url','text','dump','language','language_score','date']).to_pylist()):
    yield [i,g,j],r
if __name__=='__main__':
 p,r=next(docs(3));r['text']=r['text'][:80];print(p,r)

from flbase import *
import concurrent.futures
def batch(db):
 lines=texts(db)
 data=''.join(s+'\n.\n'+marker+' .\n' for s in lines)
 start=time.perf_counter()
 p=subprocess.run(fl,input=data,text=True,capture_output=True,check=True)
 duration=time.perf_counter()-start
 Path(db+'.raw').write_text(p.stdout)
 parse(db,p.stdout,duration)
def parse(db,s,sec):
 results=[];cur=[]
 for line in s.splitlines():
  if not line.strip():continue
  w,l,t,*_=line.split()
  if w==marker:
   assert cur[-1][0]==".";results.append(cur[:-1]);cur=None
  elif cur is None:
   assert w=='.';cur=[]
  else:cur.append((w,l,pos(t)))
 print('counts',db,len(results),len(texts(db)),flush=True)
 assert len(results)==len(texts(db));save('freeling',db,results,sec)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as e:
  list(e.map(batch,dbs))

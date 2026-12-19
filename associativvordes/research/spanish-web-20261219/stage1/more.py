from get import *
import random
ids=[random.Random(7100+i).randrange(i,min(i+5,len(src))) for i in range(0,len(src),5)]
def full(i):
 for _ in range(160):
  if Path(f'f{i}').exists():break
  time.sleep(2)
 d=Path(f'f{i}').read_bytes();n=int.from_bytes(d[-8:-4],'little')+8;b=src[i]['size'];get(i,b-n,b,f'm{i}')
if __name__=='__main__':
 with cf.ThreadPoolExecutor(10) as ex:list(ex.map(full,ids))

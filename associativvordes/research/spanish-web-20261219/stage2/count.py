from common import *
def process(i):
 c=C()
 with writer(f'pilot{i}.zst') as out:
  for r in read(inputfile(i)):
   if r['pilot']:put(out,r)
   c.update({key(l) for l in r['text'].splitlines() if 20<=len(l)<=1800})
 with open(f'keys{i}','wb') as f:
  for k,n in c.items():f.write(k+min(n,65535).to_bytes(2,'little'))
if __name__=='__main__':
 import multiprocessing as mp
 with mp.Pool(2) as pool:pool.map(process,[1,2])
 c=C()
 for i in [1,2]:
  import struct
  for k,n in struct.iter_unpack('<8sH',Path(f'keys{i}').read_bytes()):c[k]+=n
 json.dump({k.hex():n for k,n in c.items() if n>=5},open('frequent.json','w'),sort_keys=True)
 print(len(c),sum(n>=5 for n in c.values()))

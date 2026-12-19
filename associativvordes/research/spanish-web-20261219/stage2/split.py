from common import *
def split(i):
 import contextlib
 with contextlib.ExitStack() as stack:
  outs=[stack.enter_context(writer(f'split{i}_{j}.zst')) for j in range(3)]
  for n,r in enumerate(read(inputfile(i))):put(outs[n%3],r)
if __name__=='__main__':
 import multiprocessing as mp
 with mp.Pool(2) as p:p.map(split,[1,2])

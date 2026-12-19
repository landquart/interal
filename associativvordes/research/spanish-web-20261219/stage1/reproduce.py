from ranges import *
from select_es import sha
import csv
def restore(i):
 b=src[i]['size']
 get(i,b-1048576,b,f'f{i}');full(i)
with cf.ThreadPoolExecutor(8) as ex:
 list(ex.map(restore,ids))
 def block(r):
  i,a,b,name,h=r
  get(int(i),int(a),int(b),name)
  assert sha(name)==h
 list(ex.map(block,list(csv.reader(open('blocks.tsv'),delimiter='\t'))[1:]))

import io,orjson
import os,hashlib,collections,re,json,sys,zstandard as z
from pathlib import Path
C=collections.Counter
def read(p):
 with z.open(str(p),'rb') as f:
  for line in io.BufferedReader(f):yield orjson.loads(line)
def inputfile(i):return f'../Interal_ES_Web_{i}.jsonl.zst'
def writer(p):return z.open(str(p),'wb',cctx=z.ZstdCompressor(level=3))
def put(f,r):f.write(orjson.dumps(r)+b'\n')
def key(l):return hashlib.blake2b(l.strip().lower().encode(),digest_size=8).digest()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

#!/usr/bin/env python3
"""Materialize only the 24 source records needed for the V33 proof replay."""
import argparse,base64,gzip,hashlib,json
from pathlib import Path
src_pin='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
packet_pin='e835f874a94ab5c9d7d1ad9ba49c2718e60120775733fb6ec019789d1111a9fe'
out_pin='739fd6599b95b34ef1b891a341d1e07a6177625f254902925c414614e35c28f2'
def h(s):return hashlib.sha256(s).hexdigest()
def restore(src,packet,out):
 b=packet.read_bytes()
 if h(b)!=packet_pin or hashlib.file_digest(src.open('rb'),'sha256').hexdigest()!=src_pin:
  raise ValueError('original frozen dictionary / proof manifest mismatch')
 w={}
 for line in b.splitlines():
  for p in json.loads(line)['parent_dictionary_readings']:
   if p['line'] in w and w[p['line']]!=p['raw_sha256']:raise ValueError('conflicting raw hash')
   w[p['line']]=p['raw_sha256']
 es=[]
 with gzip.open(src,'rb') as f:
  for i,s in enumerate(f,1):
   if i not in w:continue
   s=s.rstrip(b'\r\n')
   if h(s)!=w[i]:raise ValueError('physical head row mismatch')
   es.append(dict(line=i,raw_sha256=w[i],raw_base64=base64.b64encode(s).decode(),source_sha256=src_pin))
   if len(es)==len(w):break
 result=gzip.compress(''.join(json.dumps(q,sort_keys=True,separators=(',',':'))+'\n' for q in es).encode(),mtime=0)
 # Preserve the original gzip OS header byte for cross-version replay.
 result=result[:9]+bytes([3])+result[10:]
 if h(result)!=out_pin:raise ValueError('24-row compact cache differs: replay with Python 3.13')
 out.write_bytes(result)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('dict','packet','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();restore(a.dict,a.packet,a.out)

#!/usr/bin/env python3
"""Snapshot supplementary sources and avoid reprocessing previously seen byte-identical works, independent of mirrors."""
from pathlib import Path
import sys,os,io,hashlib,json,collections as C
import zstandard as z
def records(f):
 with f.open('rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr:
  yield from (json.loads(l) for l in io.TextIOWrapper(rr,encoding='utf8'))
def main(out,history,files):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);h=Path(history);known=set();locks=[];revision=C.Counter()
 if h.is_file():
  for l in h.open():
   q=json.loads(l);known.add(tuple(q[:3]))
 diag=C.Counter()
 for path in files:
  f=Path(path);nm=f.name;sha=hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
  lock=out/(sha[:10]+'_'+nm)
  if not lock.exists():os.link(f,lock)
  if hashlib.file_digest(open(lock,'rb'),'sha256').hexdigest()!=sha:raise ValueError('snapshot checksum mismatch')
  locks.append({'name':nm,'snapshot_name':lock.name,'sha256':sha,'size':lock.stat().st_size})
 temp=out/'delta.tmp.zst';added=[]
 with temp.open('wb') as w,z.ZstdCompressor(level=7,write_checksum=True).stream_writer(w) as ow:
  for lock in locks:
   for q in records(out/lock['snapshot_name']):
    k=(q['source'],q['id'],hashlib.sha256(q['text'].encode('utf-8')).hexdigest())
    if k in known:diag['duplicate_work_versions']+=1;continue
    known.add(k);added.append(k);diag['new_work_versions']+=1;diag['declared_input_words']+=q['words']
    ow.write((json.dumps(q,ensure_ascii=False,separators=(',',':'))+'\n').encode())
 temp.replace(out/'delta.zst');(out/'locks.json').write_text(json.dumps({'sources':locks,'stats':diag},indent=2))
 with (out/'accepted-work-keys.jsonl').open('w') as ff:
  for a in added:ff.write(json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n')
 print(diag,flush=True)
if __name__=='__main__':main(*sys.argv[1:3],sys.argv[3:])

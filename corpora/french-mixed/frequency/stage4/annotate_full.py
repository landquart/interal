"""Deterministic full French Stage 4 runner; no legacy migration or network access. See README. Keep raw and tagged data private."""
import os,sys,io,json,hashlib,time,re,multiprocessing as mp
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import zstandard as z
ROOT=Path(os.environ.get('FR_ANNOT_OUT','fr-annotation')); MODEL=os.environ.get('FR_STANZA_DIR','stanza-models')
SOURCE=Path(sys.argv[1])
SHA=sys.argv[2]
def init():
 global pipe
 import torch, stanza
 torch.set_num_threads(int(os.environ.get('FR_THREADS','2')));torch.set_num_interop_threads(1)
 pipe=stanza.Pipeline('fr',dir=MODEL,package=None,processors={'tokenize':'combined_nocharlm','mwt':'combined','pos':'combined_nocharlm','lemma':'combined_nocharlm'},download_method=None,use_gpu=False,verbose=False,tokenize_batch_size=16,pos_batch_size=4000,lemma_batch_size=128)
def split(t):
 for m in re.finditer(r'\S[\s\S]{0,11799}(?=$|\s)|\S+',t):
  s=m.start();q=m.group().rstrip()
  if q:yield s,q
def one(job):
 b,rows=job; source=0; docs=[]; tm=time.monotonic(); total=0;mwt=0;pos={}; normalized_spans=0; anomalies=[]
 for low in range(0,len(rows),20):
  batch=rows[low:low+20]; chunks=[]; where=[]
  out=[[] for _ in batch]
  for i,d in enumerate(batch):
   for j,t in split(d['text']):chunks.append(t);where.append((i,j))
  step=0; completed_chunks=0
  while step<len(chunks):
   batch_end=step; size=0
   while batch_end<len(chunks) and (batch_end==step or (batch_end<step+35 and (4<=b<=19 or size+len(chunks[batch_end])<=48000))):
    size+=len(chunks[batch_end]);batch_end+=1
   predictions=pipe.bulk_process(chunks[step:batch_end])
   completed_chunks+=len(predictions)
   for (i,j),q,doc in zip(where[step:batch_end], chunks[step:batch_end], predictions, strict=True):
    if any(c.isalpha() for c in q):
     assert any(t.start_char is not None and t.end_char is not None and any(c.isalpha() for c in q[t.start_char:t.end_char]) for sen in doc.sentences for t in sen.tokens), (b,batch[i]["id"],j,"no lexical coverage")
    o=out[i]
    for sen in doc.sentences:
     v=[]
     for t in sen.tokens:
      a=t.start_char; e=t.end_char
      if a is None or e is None or not 0<=a<e<=len(q):raise ValueError(('offset bounds',b,batch[i]['id'],a,e))
      if q[a:e]!=t.text:
       if re.sub(r'\s+','',q[a:e])==re.sub(r'\s+','',t.text):normalized_spans+=1
       else:anomalies.append([batch[i]['id'],j+a,j+e,t.text])
      ww=[]
      for w in t.words:
       w0=getattr(w,'start_char',None);w1=getattr(w,'end_char',None)
       if w0 is None or w1 is None or q[w0:w1]!=w.text:w0=w1=None
       ww.append([w.text,w.lemma,w.upos,w.feats,None if w0 is None else j+w0,None if w1 is None else j+w1])
       total+=1;pos[w.upos]=pos.get(w.upos,0)+1
      if len(ww)>1:mwt+=1
      v.append([j+a,j+e,ww])
     o.append(v)
   step=batch_end
  assert completed_chunks==len(chunks), (b,low,completed_chunks,len(chunks))
  for d,t in zip(batch,out,strict=True):
   assert t and any(s for s in t), (b,d["id"],"empty annotated document")
   source+=d['words'];docs.append([d['_index'],d['id'],d.get('source'),d.get('genre'),d.get('sha256'),d['words'],t])
 p=ROOT/f'blk-{b:05}.jsonl.zst'; tmp=p.with_suffix('.tmp')
 with tmp.open('wb') as f,z.ZstdCompressor(level=3).stream_writer(f) as w:
  for row in docs:w.write((json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n').encode())
 tmp.replace(p)
 with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 if anomalies:
  (ROOT/f'blk-{b:05}.span-anomalies.json').write_text(json.dumps(anomalies,ensure_ascii=False)+'\n')
 metric=dict(block=b,source_input_sha256=SHA,records=len(docs),source_words=source,analyzer_words_with_punct=total,mwt=mwt,whitespace_normalized_parent_spans=normalized_spans,other_normalized_parent_spans=len(anomalies),upos=pos,first_row=docs[0][0],last_row=docs[-1][0],sha256=sha,seconds=round(time.monotonic()-tm,3),bytes=p.stat().st_size)
 (ROOT/f'blk-{b:05}.metrics.json').write_text(json.dumps(metric)+'\n')
 return metric
def src():
 with SOURCE.open('rb') as f,z.ZstdDecompressor().stream_reader(f) as zf:
  dd=[];n=0; block=0
  for i,l in enumerate(io.TextIOWrapper(zf,encoding='utf-8')):
   r=json.loads(l);r['_index']=i;dd.append(r);n+=r['words']
   if len(dd)>=300 or n>=45000:
    yield block,dd;block+=1;dd=[];n=0
  if dd:yield block,dd
if __name__=='__main__':
 with SOURCE.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
 if actual!=SHA:raise SystemExit('input SHA mismatch')
 start=time.monotonic();n=0; s=0
 ROOT.mkdir(exist_ok=True,parents=True)
 old={}
 if (ROOT/'metrics.jsonl').exists():
  for l in (ROOT/'metrics.jsonl').open():
   d=json.loads(l); b=d['block']; pp=ROOT/f'blk-{b:05}.jsonl.zst'
   if b in old or not pp.is_file() or hashlib.sha256(pp.read_bytes()).hexdigest()!=d['sha256']:raise ValueError(('invalid disk checkpoint',b))
   old[b]=d
 workers=int(os.getenv('FR_WORKERS','3'))
 with ProcessPoolExecutor(workers,initializer=init,mp_context=mp.get_context('spawn')) as pool, (ROOT/'metrics.jsonl').open('a', buffering=1) as of:
  pending=[]
  while True:
   for j in src():
    b=j[0]
    if b in old:continue
    pending.append(pool.submit(one,j))
    if len(pending)>=workers*2:
     d=pending.pop(0).result();of.write(json.dumps(d)+'\n');n+=1;s+=d['source_words'];print('FINISHED',d, 'total_new',n,s,'wall',round(time.monotonic()-start,1),flush=True)
   for f in pending:
    d=f.result();of.write(json.dumps(d)+'\n');n+=1;s+=d['source_words'];print('FINISHED',d,'total_new',n,s,'wall',round(time.monotonic()-start,1),flush=True)
   break
 (ROOT/'annotation.complete').write_text(str(SHA)+'\n')

#!/usr/bin/env python3
"""Materialize new verified sources into interleavable, coherent fragments and screen their surface language independently; original input files left intact."""
import argparse,sys,subprocess,re,os,io,hashlib,json,collections as C,unicodedata as U
from pathlib import Path
import zstandard as z
from fr_screen import WORD,prepare
SENT=re.compile(r'[.!?…][»”’"\')\]]*\s|\n')
def pieces(text,maxwords=1400):
 text=U.normalize('NFC',text);w=list(WORD.finditer(text));n=len(w)
 if n<=maxwords:
  if text.strip():yield text.strip(),n,0,len(text)
  return
 i=0;beg=0
 while i<n:
  stop=min(n,i+maxwords)
  if stop!=n:
   lower=i+maxwords*2//3
   while stop>lower and not SENT.search(text[w[stop-1].end():w[stop].start()]):stop-=1
   if stop==lower:stop=i+maxwords
  end=w[stop].start() if stop<n else len(text)
  a=text[beg:end].strip()
  if a:yield a,stop-i,beg,end
  i=stop;beg=end
def build(files,out,model,binary):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 cmd=[str(binary),'predict-prob',str(model),'-','3']
 c=C.Counter(); qc=C.defaultdict(C.Counter);locks=[]
 tmp=out/'segments.tmp.zst'
 with open(tmp,'wb') as w,z.ZstdCompressor(level=3,write_checksum=True).stream_writer(w) as ow:
  buf=[]
  def flush():
   if not buf:return
   x=b''.join((' '.join(g['text'].split())[:12000]+'\n').encode() for g in buf)
   o=subprocess.run(cmd,input=x,stdout=subprocess.PIPE,check=True)
   rows=o.stdout.decode('utf8').splitlines()
   if len(rows)!=len(buf):raise ValueError(('lid-count',len(rows),len(buf)))
   for d,row in zip(buf,rows):
    s=d['source'];a=row.split();lab={u:float(v) for u,v in zip(a[::2],a[1::2])};q=lab.get('__label__fr',0)
    # Brief spontaneous or interactional stretches have weaker evidence; transcriptions have manual source verification too.
    mn=.49 if d['genre'] in ('speech','discussion') and d['words']<30 else .69
    if q<mn:qc[s]['LID_hold_words']+=d['words'];qc[s]['LID_hold_fragments']+=1;continue
    d['lang_confidence']=round(q,6);d['language_detector']='fastText-lid176-ftz-8f3472cf';ow.write((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode());qc[s]['LID_eligible_words']+=d['words'];qc[s]['LID_eligible_fragments']+=1
   buf.clear()
  for f in files:
   f=Path(f);locks.append({'filename':f.name,'bytes':f.stat().st_size,'sha256':hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()})
   with f.open('rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr:
    for ln in io.TextIOWrapper(rr,encoding='utf8'):
     d=json.loads(ln);s=d['source'];original=d['text'];qc[s]['input_records']+=1;qc[s]['input_declared_words']+=d['words']
     windows=list(pieces(original));recount=sum(k for t,k,_,__ in windows);qc[s]['recount_delta']+=recount-d['words']
     for i,(piece,n,b,e) in enumerate(windows):
      if n<=0:continue
      rec=d.copy();rec['text']=piece;rec['words']=n
      if len(windows)>1:
       rec.update(id=hashlib.sha256((d['id']+'\0surface-offset\0'+str(b)+'\0'+str(e)).encode()).hexdigest()[:32],owner_document_id=d['id'],fragment=i,start_char_NFC=b,end_char_NFC=e)
      buf.append(rec)
      if len(buf)>=64:flush()
  flush()
 tmp.replace(out/'segments.zst');(out/'new-source-lock.json').write_text(json.dumps({'sources':locks,'stats':qc},ensure_ascii=False,indent=2));prepare(out/'segments.zst',out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('model');p.add_argument('binary');p.add_argument('files',nargs='+');a=p.parse_args();build(a.files,a.out,a.model,a.binary)


#!/usr/bin/env python3
"""Independent windowed French language verification of physical documents. Surface only.
Uses pinned LID-176.ftz, no external inference calls. Low confidence is a review/exclusion, not a translation diagnosis.
Each retained intermediate has a deterministic ID+SHA and window counts. Never outputs text."""
from pathlib import Path
import io,os,subprocess,hashlib,collections as C,sys,json
import zstandard as z
from fr_screen import WORD
def analyze(source_dir,model,binary):
 dir=Path(source_dir); src=dir/'clean.zst'; dst=dir/'lid-review-holds.jsonl';tmp=dst.with_suffix('.tmp');counter=C.defaultdict(C.Counter); run=0
 with src.open('rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr,tmp.open('w') as fo:
  batch=[];win=[]
  def flush():
   if not win:return
   q=subprocess.run([binary,'predict-prob',model,'-','3'],input=('\n'.join(win)+'\n').encode(),stdout=subprocess.PIPE,check=True)
   probs=[]
   for ln in q.stdout.decode().splitlines():
    xs=ln.split();probs.append(next((float(sc) for la,sc in zip(xs[::2],xs[1::2]) if la=='__label__fr'),0))
   if len(probs)!=len(win):raise RuntimeError(('language-output mismatch',len(probs),len(win)))
   for id_,g,src,words,i,j in batch:
    pp=probs[i:j]; low=.08 if g in ('speech','discussion') and words<10 else (.32 if g in ('speech','discussion') and words<35 else (.56 if words<30 or g=='speech' else .68))
    whole=pp[0];bad=whole<low or (len(pp)>1 and sum(p<.44 for p in pp[1:])>=max(1,(len(pp[1:])+3)//4))
    counter[src]['checked_documents']+=1;counter[src]['checked_words']+=words
    if bad:counter[src]['held_records']+=1;counter[src]['held_words']+=words;fo.write(json.dumps({'id':id_,'reasons':['windowed_French_language_review'],'words':words,'whole_fr':round(whole,5),'win_min_fr':round(min(pp),5)},ensure_ascii=False,separators=(',',':'))+'\n')
   batch.clear();win.clear()
  for row in io.TextIOWrapper(rr,encoding='utf8'):
   d=json.loads(row);t=' '.join(d['text'].split()).replace('\x00','') or '?';i=len(win);n=d['words'];win.append(t[:24000]);terms=t.split(' ')
   if len(terms)>120:
    L=90
    for start in range(0,len(terms),L):
     ss=terms[start:start+L]
     if len(ss)>=35:win.append(' '.join(ss))
   batch.append((d['id'],d['genre'],d['source'],n,i,len(win)))
   if len(win)>=1800:flush()
  flush()
 tmp.replace(dst); sha=hashlib.file_digest(src.open('rb'),'sha256').hexdigest()
 (dir/'language-audit.json').write_text(json.dumps({'clean_input_sha':sha,'model_sha256':hashlib.file_digest(open(model,'rb'),'sha256').hexdigest(),'by_source':counter},ensure_ascii=False,indent=2));print('checked',sum(x['checked_documents'] for x in counter.values()),'held',sum(x['held_records'] for x in counter.values()),'words',sum(x['held_words'] for x in counter.values()),flush=True)
if __name__=='__main__':analyze(*sys.argv[1:])


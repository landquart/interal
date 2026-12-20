#!/usr/bin/env python3
"""Aggregate-only pretokenized and raw English UD evaluation."""
import argparse, collections, hashlib, json, math, time, unicodedata
from pathlib import Path
C=collections.Counter
CLITIC={"n't","'s","'re","'ve","'m","'ll","'d","n’t","’s","’re","’ve","’m","’ll","’d"}
def conllu(txt):
 doc=''; sent={}; rows=[]
 for line in (txt+'\n\n').splitlines():
  if not line:
   if rows:yield doc,sent.get('sent_id',''),sent.get('text',''),rows
   rows=[];sent={};continue
  if line.startswith('# '):
   k,sep,v=line[2:].partition(' = ')
   if sep:
    if k=='newdoc id':doc=v
    else:sent[k]=v
   continue
  fields=line.split('\t')
  if len(fields)!=10:raise ValueError(('Invalid CoNLL-U row',len(fields)))
  i,f,l,p,*_,m=fields
  if '.' not in i:rows.append((i,f,l,p,m))
def source(doc,sid):
 if len(sid)>4 and sid[0] in 'nw' and sid[1:3].isdigit():return ('news' if sid[0]=='n' else 'wiki')+('_original' if sid[1:3]=='01' else '_translated')
 if doc.startswith(('GUM_','GENTLE_')):return doc.split('_')[1]
 return next((k for k in ('weblog','newsgroup','email','reviews','answers') if doc.casefold().startswith(k)),'other')
def group(rows):
 counts={int(i.split('-')[0]):(int(i.split('-')[1]),f,m) for i,f,l,p,m in rows if '-' in i}
 words={int(i):(i,f,l,p,m) for i,f,l,p,m in rows if i.isdigit()}
 chunks=[];k=1
 while k<=len(words):
  if k in counts:
   b,f,m=counts[k];chunks.append((f,m,[words[j] for j in range(k,b+1)]));k=b+1
  else:
   v=words[k];chunks.append((v[1],v[4],[v]));k+=1
 return chunks
def norm(s):return unicodedata.normalize('NFC',s).casefold().replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"')
def spans(txt,chunks):
 out={};surface=[];q=0
 for f,m,ww in chunks:
  while q<len(txt) and txt[q].isspace():q+=1
  b=q+len(f)
  if norm(txt[q:b])!=norm(f):return None
  surface.append((q,b));a=q
  if len(ww)==1:out[(q,b)]=ww[0]
  elif norm(''.join(v[1] for v in ww))==norm(f):
   for r in ww:
    b2=a+len(r[1]);out[(a,b2)]=r;a=b2
  q=b
 if txt[q:].strip():return None
 return surface,out
def ci(k,n):
 if not n:return None
 z=1.959963984540054;p=k/n;a=1+z*z/n
 root=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
 return [(p+z*z/(2*n)-root)/a,(p+z*z/(2*n)+root)/a]
def summary(c):
 n=c['n']; keys=('lemma','lemma_folded','upos','both')
 return {**c,**{k+'_rate':c[k]/n if n else None for k in keys},**{k+'_wilson95':ci(c[k],n) for k in keys}}
def classes(r,ismwt):
 f,l,p=r[1:4]; out=['all','upos:'+p]
 if p not in {'PUNCT','SYM'}:out.append('lexical_or_number')
 if p in {'AUX','VERB'}:out.append('verb_or_aux')
 if p=='NUM' or any(c.isdigit() for c in f):out.append('number_or_digit')
 if norm(f) in CLITIC:out.append('contraction_component')
 if ismwt:out.append('inside_multiword_token')
 if '-' in f and f!='-':out.append('hyphenated')
 return out
def accumulate(c,g,p):
 gl,gp=g[2:4];pl,pp=p[2:4]
 if gl in {'_',''} or gp in {'_',''}:c['missing_gold']+=1;return
 gl=unicodedata.normalize('NFC',gl);pl=unicodedata.normalize('NFC',pl)
 c['n']+=1;l=gl==pl;f=gl.casefold()==pl.casefold();u=gp==pp
 c['lemma']+=l;c['lemma_folded']+=f;c['upos']+=u;c['both']+=l and u
 c[('L+' if l else 'L-')+('P+' if u else 'P-')]+=1
def sha(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def model(a):
 if a.engine=='spacy':
  import spacy
  from spacy.tokens import Doc
  spacy.require_cpu()
  nlp=spacy.load(a.model,exclude=['ner','parser','senter'])
  def preds(txt,g,cs,raw):
   if raw:res=nlp(txt)
   else:
    exits={ww[-1][0]:m for f,m,ww in cs}
    res=nlp(Doc(nlp.vocab,words=[v[1] for v in g],spaces=[r[0] in exits and 'SpaceAfter=No' not in exits[r[0]] for r in g]))
   return [(str(i+1),t.text,t.lemma_,t.pos_,'_') for i,t in enumerate(t for t in res if not t.is_space)]
  return preds,{'engine_version':spacy.__version__,'model_version':nlp.meta.get('version'),'pipeline':nlp.pipe_names}
 if a.engine=='stanza':
  import stanza,torch
  torch.set_num_threads(1)
  common=dict(lang='en',dir=a.resources,package=(None if a.package_map else a.model),use_gpu=False,download_method=None,verbose=False)
  package=json.loads(a.package_map) if a.package_map else None
  def build(gold):
   keys='tokenize,pos,lemma' if gold else 'tokenize,mwt,pos,lemma'
   ps={k:package[k] for k in keys.split(',')} if package else keys
   return stanza.Pipeline(processors=ps,tokenize_pretokenized=gold,**common)
  nlp=build(True) if a.mode in ('gold','both') else None
  raw_nlp=build(False) if a.mode in ('raw','both') else None
  def preds(txt,g,cs,raw):
   d=raw_nlp(txt) if raw else nlp([[v[1] for v in g]])
   rr=[]
   for sen in d.sentences:
    shift=sum(1 for i,*_ in rr if i.isdigit())
    for tok in sen.tokens:
     r=[(str(w.id+shift),w.text,w.lemma or '_',w.upos or '_',w.misc or '_') for w in tok.words]
     if len(r)>1:rr.append((r[0][0]+'-'+r[-1][0],tok.text,'_','_',tok.misc or '_'))
     rr+=r
   return rr
  return preds,{'engine_version':stanza.__version__,'package':a.model,'package_map':package}
 if a.engine=='udpipe':
  import ufal.udpipe as u
  mdl=u.Model.load(a.model)
  if mdl is None:raise ValueError('Could not load UDPipe model')
  pipe=u.Pipeline(mdl,'tokenize',u.Pipeline.DEFAULT,u.Pipeline.NONE,'conllu')
  def preds(txt,g,cs,raw):
   if raw:
    err=u.ProcessingError();v=pipe.process(txt,err)
    if err.occurred():raise RuntimeError(err.message)
    rr=[]
    for _,__,___,rs in conllu(v):
     off=sum(1 for i,*_ in rr if i.isdigit())
     for i,f,l,p,m in rs:rr.append(('-'.join(str(int(x)+off) for x in i.split('-')),f,l,p,m))
    return rr
   sen=u.Sentence()
   for i,f,*_ in g:sen.addWord(f)
   if not mdl.tag(sen,u.Model.DEFAULT):raise RuntimeError('UDPipe tag failed')
   return [(str(w.id),w.form,w.lemma,w.upostag,'_') for w in sen.words if w.id>0]
  return preds,{'engine_version':getattr(u,'__version__',None),'model_file_sha256':sha(Path(a.model))}
def process(path,pred,raw,limit):
 errors=C(); cat=collections.defaultdict(C); dom=collections.defaultdict(C); confusion=C(); segment=C(); docs=set(); secs=0;ss=0
 for ix,(doc,sid,txt,rows) in enumerate(conllu(path.read_text(encoding='utf-8'))):
  if limit and ix>=limit:break
  docs.add(doc or sid);ds=source(doc,sid);cs=group(rows)
  g=[r for r in rows if r[0].isdigit()]
  mwts={r[0] for _,__,ww in cs if len(ww)>1 for r in ww}
  if raw:segment['gold_word_all_sentences']+=len(g)
  if raw and not txt:errors['raw_gold_text_missing']+=1;continue
  t=time.perf_counter();q=pred(txt,g,cs,raw);secs+=time.perf_counter()-t;ss+=1
  if raw:
   pred_chunks=group(q);gs=spans(txt,cs);ps=spans(txt,pred_chunks)
   segment['pred_word_all_sentences']+=sum(1 for r in q if r[0].isdigit())
   segment['gold_surface_all_sentences']+=len(cs);segment['pred_surface_all_sentences']+=len(pred_chunks)
   if gs is None or ps is None:
    if gs is None:errors['raw_unalignable_gold']+=1
    if ps is None:errors['raw_unalignable_predicted']+=1
    continue
   a,b=gs;aa,bb=ps; segment['surface_reference']+=len(a);segment['surface_predicted']+=len(aa);segment['surface_match']+=len(set(a)&set(aa))
   segment['word_reference_all']+=len(g);segment['word_predicted_all']+=sum(1 for r in q if r[0].isdigit())
   segment['word_alignable_gold']+=len(b);segment['word_alignable_predicted']+=len(bb)
   matches=sorted(b.keys()&bb.keys());segment['word_exact_aligned']+=len(matches);pairs=[(b[x],bb[x]) for x in matches]
  else:
   if len(g)!=len(q) or any(x[1]!=y[1] for x,y in zip(g,q)):raise ValueError('Gold tokens changed at '+sid)
   pairs=zip(g,q)
  for a,b in pairs:
   for c in classes(a,a[0] in mwts):accumulate(cat[c],a,b)
   accumulate(dom[ds],a,b)
   if a[3] not in {'_',''} and b[3]!=a[3]:confusion[a[3]+'→'+b[3]]+=1
 def rate(a,b):return a/b if b else None
 x=segment['surface_match'];r=segment['surface_reference'];p=segment['surface_predicted'];total=segment['word_reference_all']
 return {'gold_sha256':sha(path),'mode':'raw' if raw else 'gold','sentences_run':ss,'documents':len(docs),'inference_seconds':secs,'errors':errors,'segmentation':segment,'surface_precision':rate(x,p),'surface_recall':rate(x,r),'surface_f1':rate(2*x,p+r),'aligned_gold_word_coverage':rate(segment['word_exact_aligned'],total),'strict_raw_word_f1_all_sentences':rate(2*segment['word_exact_aligned'],segment['gold_word_all_sentences']+segment['pred_word_all_sentences']),'raw_upos_recall_all_sentences':rate(cat['all']['upos'],segment['gold_word_all_sentences']),'raw_lemma_recall_all_sentences':rate(cat['all']['lemma'],segment['gold_word_all_sentences']),'categories':{k:summary(v) for k,v in cat.items()},'domains':{k:summary(v) for k,v in dom.items()},'upos_confusions':dict(confusion.most_common())}
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--engine',choices=['spacy','stanza','udpipe'],required=True)
 ap.add_argument('--model',required=True)
 ap.add_argument('--resources',default=str(Path.home()/ 'stanza_resources'))
 ap.add_argument('--package-map')
 ap.add_argument('--mode',choices=['gold','raw','both'],default='both')
 ap.add_argument('--limit',type=int)
 ap.add_argument('--out',type=Path,required=True)
 ap.add_argument('paths',type=Path,nargs='+')
 a=ap.parse_args();t=time.perf_counter();pred,meta=model(a);meta['initialize_seconds']=time.perf_counter()-t
 oo={}
 for path in a.paths:
  for m in ['gold','raw'] if a.mode=='both' else [a.mode]:
   oo[path.name+':'+m]=process(path,pred,m=='raw',a.limit)
   print(path.name,m,oo[path.name+':'+m]['categories'].get('all',{}),flush=True)
   tmp=a.out.with_suffix('.partial');tmp.write_text(json.dumps({'model_info':meta,'model':a.model,'limit':a.limit,'results':oo},indent=2,ensure_ascii=False)+'\n');tmp.replace(a.out)
if __name__=='__main__':main()

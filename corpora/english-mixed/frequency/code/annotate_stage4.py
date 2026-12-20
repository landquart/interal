#!/usr/bin/env python3
"""Stage4: pinned contextual tagging, complete coverage from same model, atomically checkpointed shards.
Output is private, not a public artefact: surface forms and offsets may reconstruct source text.
"""
from __future__ import annotations
import argparse,collections,concurrent.futures,hashlib,io,json,multiprocessing as mp,os,re,resource,sys,time,traceback,unicodedata
from pathlib import Path
import zstandard as zstd
import stage1_build as s

T=('form','lemma','upos','xpos','feats','space_after','start','end')
KEEP=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split())
U4=frozenset(('spacy-lg','stanza-fast','stanza-char','stanza-mixed','udpipe'))
MAX_SEG_CHARS=17000
BATCH_CHARS=28000
NLP=None

def canon(a):
    return unicodedata.normalize('NFKC',a).translate(str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"'}))
def safe_cuts(t,cap=MAX_SEG_CHARS):
    # Work in original offsets. Long documents may be cut only at an existing sentence/paragraph or whitespace boundary.
    p=0
    while p<len(t):
        span=min(len(t),p+cap);cut=span
        if span<len(t):
            lo=max(p+cap//2,p)
            for regex in (r'\n[ \t\r]*\n',r'[.!?][\"”\'’)]?[ \t\r\n]+',r'\s+'):
                ms=list(re.finditer(regex,t[lo:span]+' ' if regex==r'\s+' else t[lo:span]))
                for last in reversed(ms):
                    b=lo+last.end()
                    if b<=span and 0<b<len(t) and t[b-1].isspace():cut=b;break
                if cut!=span or (t[span-1].isspace() or t[span].isspace()):break
            if cut==span and not (t[span-1].isspace() or t[span].isspace()):
                # Rare base64-like token: take whole contiguous run, rather than invent two words.
                while cut<len(t) and not t[cut].isspace():cut+=1
                if cut-p>cap*4:raise ValueError('unusually long unbreakable segment')
        piece=t[p:cut]
        if piece.strip():yield p,piece
        p=cut

def subspans(raw,start,end,forms):
    pos=start;rows=[]
    for f in forms:
        e=pos+len(f)
        if e>end or canon(raw[pos:e])!=canon(f):return [(start,end) for _ in forms],True
        rows.append((pos,e));pos=e
    if pos!=end:return [(start,end) for _ in forms],True
    return rows,False
def token(form,lemma,upos,tag,m,space,a,b):
    if not form or not isinstance(lemma,str) or not lemma or upos not in KEEP or not (type(a) is int and type(b) is int and 0<=a<b):
        raise ValueError(f'not a complete UD token {upos!r} a={a} b={b}')
    return [form,lemma,upos,tag or '_',m or '_',bool(space),a,b]
def stanza_round(texts):
    import stanza
    out=[]
    ds=NLP.bulk_process([stanza.Document([],text=t) for t in texts])
    if len(ds)!=len(texts):raise ValueError('corpus batch size')
    for raw,d in zip(texts,ds):
        if d.text!=raw:raise ValueError('mutated input')
        full=[];mix=0
        for seq in d.sentences:
            row=[]
            for tk in seq.tokens:
                a,b=tk.start_char,tk.end_char
                if not (isinstance(a,int) and isinstance(b,int) and 0<=a<b<=len(raw)):raise ValueError('missing Stanza token span')
                words=tk.words; sp,mwt=subspans(raw,a,b,[w.text for w in words]);mix+=mwt
                for j,(w,(left,right)) in enumerate(zip(words,sp)):
                    if w.text.isspace():continue
                    row.append(token(w.text,w.lemma or '_',w.upos or 'X',w.xpos,w.feats,j==len(words)-1 and (right==len(raw) or raw[right].isspace()),left,right))
            if row:full.append(row)
        out.append((full,mix))
    return out
def spacy_round(texts):
    out=[]
    for d in NLP.pipe(texts,batch_size=min(len(texts),40)):
        result=[];same=[]
        # Keep natural line breaks and sentence punctuation as advisory boundaries for rule contexts only.
        for w in d:
            if w.is_space:
                if '\n' in w.text and same:result.append(same);same=[]
                continue
            same.append(token(w.text,w.lemma_,w.pos_,w.tag_,str(w.morph),bool(w.whitespace_),w.idx,w.idx+len(w.text)))
            if w.text in ('.','!','?') and w.whitespace_:result.append(same);same=[]
        if same:result.append(same)
        out.append((result,0))
    return out
def align_udpipe_range(raw,start,form,misc):
    # Library provides character ranges with tokenizer=ranges. Independently validate; fallback only exact forward source match.
    mr=re.search(r'(?:^|\|)TokenRange=(\d+):(\d+)',misc)
    if mr:
        a,b=map(int,mr.groups())
        if a>=start and b<=len(raw) and canon(raw[a:b]).replace(' ','')==canon(form).replace(' ',''):return a,b
    z=raw.find(form,start)
    if z>=start and (z==start or raw[start:z].isspace()):return z,z+len(form)
    raise ValueError('cannot trace UDPipe token to source span')
def udpipe_round(texts):
    import ufal.udpipe as u
    pipe=NLP
    res=[]
    for t in texts:
        err=u.ProcessingError();co=pipe.process(t,err)
        if err.occurred():raise ValueError(err.message)
        full=[];mix=0;offset=0
        for ss in co.split('\n\n'):
            ls=[l.split('\t') for l in ss.splitlines() if l and not l.startswith('#')]
            rg={}; rr=[]
            for i,f,l,pos,x,m,_,_,_,misc in ls:
                if '.' in i:continue
                if '-' in i:
                    a,b=align_udpipe_range(t,offset,f,misc);lo,hi=map(int,i.split('-'));parts=[y[1] for y in ls if y[0].isdigit() and lo<=int(y[0])<=hi]
                    bounds,same=subspans(t,a,b,parts);mix+=same
                    for j,k in enumerate(range(lo,hi+1)):rg[k]=(*bounds[j],k==hi)
                    offset=b;continue
                v=rg.get(int(i))
                if v:a,b,space=v;space=space and (b==len(t) or t[b].isspace())
                else:a,b=align_udpipe_range(t,offset,f,misc);offset=b;space=b==len(t) or t[b].isspace()
                rr.append(token(f,l,pos,x,m,space,a,b))
            if rr:full.append(rr)
        res.append((full,mix))
    return res

def init(engine,models):
    global NLP,ENGINE
    ENGINE=engine
    if engine=='spacy-lg':
        import spacy
        spacy.require_cpu()
        NLP=spacy.load('en_core_web_lg',exclude=['parser','ner','senter'])
    elif engine.startswith('stanza'):
        import stanza,torch
        torch.set_num_threads(1)
        try:torch.set_num_interop_threads(1)
        except RuntimeError:pass
        pos='combined_nocharlm' if engine=='stanza-fast' else 'combined_charlm'
        lemma='combined_charlm' if engine=='stanza-char' else 'combined_nocharlm'
        NLP=stanza.Pipeline('en',dir=str(models/'stanza'),package=None,processors={'tokenize':'combined','mwt':'combined','pos':pos,'lemma':lemma},use_gpu=False,download_method=None,verbose=False)
    elif engine=='udpipe':
        import ufal.udpipe as u
        mdl=u.Model.load(str(models/'english-ewt-ud-2.5-191206.udpipe'))
        if mdl is None:raise ValueError('no model')
        NLP=u.Pipeline(mdl,'tokenize',u.Pipeline.DEFAULT,u.Pipeline.NONE,'conllu')
    else:raise ValueError(engine)

def dispatch(texts):
    return {'spacy-lg':spacy_round,'stanza-fast':stanza_round,'stanza-char':stanza_round,'stanza-mixed':stanza_round,'udpipe':udpipe_round}[ENGINE](texts)

def generated(docs,batch_cap=BATCH_CHARS):
    win=[]; mapping=[]; done=[[] for _ in docs];sharing=collections.Counter()
    def flush():
        if not win:return
        out=dispatch(win)
        if len(out)!=len(win):raise ValueError('lost chunk')
        for (di,start),(sents,mwt) in zip(mapping,out):
            sharing[di]+=mwt
            for seq in sents:
                for w in seq:w[6]+=start;w[7]+=start
                done[di].append(seq)
        win.clear();mapping.clear()

    cost=0
    for i,d in enumerate(docs):
        for start,t in safe_cuts(d['text']):
            if cost+len(t)>batch_cap and win:flush();cost=0
            win.append(t);mapping.append((i,start));cost+=len(t)
    flush()
    for i,d in enumerate(docs):
        if not done[i]:raise ValueError('empty annotation for '+d['id'])
        yield {'id':d['id'],'source':d['source'],'genre':d['genre'],'sha256':d['sha256'],'original_text_sha256':d.get('original_text_sha256',d['sha256']),
               'preliminary_words':d['words'],'country':d.get('country'),'date':d.get('date'),'license':d.get('license'),'shared_mwt_spans':sharing[i],
               'paragraph_blocks':sum(1 for _ in safe_cuts(d['text'])),'sentences':done[i]}

def validation(d,a):
    must=['id','source','genre','sha256','license']
    if any(d[k]!=a[k] for k in must) or d['words']!=a['preliminary_words']:raise ValueError('doc identity')
    t=d['text']; masked=bytearray(len(t)); last=0;prev=None;nn=0;c=collections.Counter()
    for ss in a['sentences']:
        for f,l,p,x,m,w,lo,hi in ss:
            if p not in KEEP or not l or lo<last or hi>len(t) or lo>=hi or not t[lo:hi].strip():raise ValueError('bad aligned token')
            if canon(t[lo:hi])!=canon(f):
                # Allow a normalized spelling within the same attested surface span (incl. recognized multi-word tokens), never an invented gap.
                if (lo,hi)!=prev:c['source_form_normalized_or_split']+=1
            prev=(lo,hi);last=lo
            masked[lo:hi]=b'\1'*(hi-lo)
            nn+=1;c['upos_'+p]+=1
    unaligned=sum(1 for i,c in enumerate(t) if not masked[i] and not c.isspace() and c not in '\u200d\u200c\uFEFF')
    unalign_alpha=sum(1 for i,c in enumerate(t) if not masked[i] and c.isalnum())
    if unalign_alpha:raise ValueError('alphanumeric source gap ('+str(unalign_alpha)+')')
    c['unaligned_nonspace_allow_nonlexical']=unaligned;c['annotated_tokens']=nn
    c['shared_mwt_spans']+=a['shared_mwt_spans'];c['long_doc_splitting_seams']+=max(0,a['paragraph_blocks']-1)
    return c

def source(block,indir):
    p=indir/block['filename']
    if s.strong(p)!=block['sha256']:raise ValueError('invalid clean shard hash')
    return p
def run_one(inp,out,block,signature):
    num=block['block'];p=out/f'annotations-{num:04d}.jsonl.zst';m=out/f'annotations-{num:04d}.json'
    if m.exists():
        r=json.loads(m.read_text())
        if not p.exists() or r['signature']!=signature or r['input_sha256']!=block['sha256'] or r['annotation_sha256']!=s.strong(p):raise ValueError('checkpoint integrity '+str(num))
        return ('reused',num,r['have_docs'],r['annotated_tokens'],r['remark'],r['annotation_sha256'])
    c=collections.Counter();h=hashlib.sha256();sh=hashlib.sha256();tmp=p.with_suffix('.part');src=source(block,inp);start=time.monotonic();n=mw=0
    def emit(batch,z):
        nonlocal n,mw
        for d,a in zip(batch,generated(batch),strict=True):
            c.update(validation(d,a));row=s.dump(a).encode()+b'\n';z.write(row);sh.update(a['id'].encode()+b'\n');h.update(row);n+=1;mw+=d['words']
    with tmp.open('wb') as f,zstd.ZstdCompressor(level=7,write_checksum=True).stream_writer(f,closefd=False) as w:
        batch=[];cost=0
        for d in s.zlines(src):
            t=len(d['text'])
            if batch and cost+t>BATCH_CHARS*3:emit(batch,w);batch=[];cost=0
            cost+=t;batch.append(d)
        if batch:emit(batch,w)
        w.flush(zstd.FLUSH_FRAME)
    if n!=block['documents'] or mw!=block['preliminary_words']:raise ValueError('shard document/token loss')
    tmp.replace(p)
    r={'block':num,'signature':signature,'input_sha256':block['sha256'],'annotation_sha256':s.strong(p),'annotation_jsonl_sha256':h.hexdigest(),'all_ids_sha256':sh.hexdigest(),'have_docs':n,'preliminary_words':mw,'annotated_tokens':c['annotated_tokens'],'tokens_schema':T,'remark':dict(c),'duration_seconds_local':round(time.monotonic()-start,3),'max_rss_kib_local':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    s.put_json(m,r)
    return ('new',num,n,c['annotated_tokens'],dict(c),r['annotation_sha256'])

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--in',type=Path,required=True,dest='indir');a.add_argument('--out',type=Path,required=True);a.add_argument('--engine',choices=sorted(U4),required=True);a.add_argument('--models',type=Path,required=True);a.add_argument('--model-lock',type=Path,required=True);a.add_argument('--workers',type=int,default=3);a.add_argument('--max-blocks',type=int);a.add_argument('--only-blocks',nargs='*',type=int);x=a.parse_args()
    man=json.loads((x.indir/'clean-manifest.json').read_text());lock=json.loads(x.model_lock.read_text())
    artifact={'stage':4,'engine':x.engine,'clean_manifest_sha256':s.strong(x.indir/'clean-manifest.json'),'model_lock':lock[x.engine],'program_sha256':s.strong(Path(__file__)),
              'source_stage2_words':sum(k['preliminary_words'] for k in man['blocks']),'schema':T,'unformatted_batch_chars':BATCH_CHARS}
    tag=s.HASH(s.dump(artifact).encode()); sel=sorted(man['blocks'],key=lambda t:(-t['preliminary_words'],t['block']))
    if x.only_blocks:sel=[v for v in sel if v['block'] in set(x.only_blocks)]
    if x.max_blocks is not None:sel=sel[:x.max_blocks]
    x.out.mkdir(exist_ok=True,parents=True)
    s.put_json(x.out/'engine-lock.json',dict(artifact,content_signature=tag))
    cnt=collections.Counter();errors=[];start=time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(x.workers,initializer=init,initargs=(x.engine,x.models),mp_context=mp.get_context('fork')) as p:
        fs={p.submit(run_one,x.indir,x.out,blk,tag):blk['block'] for blk in sel}
        for f in concurrent.futures.as_completed(fs):
            try:how,b,n,m,rc,sha=f.result()
            except Exception as e:
                errors.append({'block':fs[f],'exception':type(e).__name__,'cause':str(e)[:400]});print(s.dump({'failure_block':fs[f],'exception':type(e).__name__,'cause':str(e)[:400]}),flush=True);continue
            cnt['documents']+=n;cnt['annotated_tokens']+=m;cnt['blocks']+=1;cnt[how+'_blocks']+=1
            print(s.dump({'block':b,'docs':n,'tokens':m,'state':how,'sha256':sha,'all_checked_blocks':cnt['blocks'],'elapsed_seconds':round(time.monotonic()-start,1)}),flush=True)
    if errors:s.put_json(x.out/'failure-summary.json',errors)
    print(s.dump(dict(cnt,failures=len(errors))),flush=True)
    if errors:raise SystemExit(2)
if __name__=='__main__':main()

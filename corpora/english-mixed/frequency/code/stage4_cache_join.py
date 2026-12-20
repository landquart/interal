#!/usr/bin/env python3
"""Replay canonical Stage 4 using compatible per-document checkpoint rows.

A recovered primary annotation is reusable only with equal cleaned SHA, identity,
license, source, genre, metadata, model files, engine, runtime and segmentation.
Every final block still uses the original invariant/alignment checks.
"""
from __future__ import annotations
import argparse,collections,concurrent.futures,hashlib,json,multiprocessing as mp,sqlite3,time
from pathlib import Path
import zstandard as zstd
import annotate_stage4 as a
import stage1_build as s

GEN_ORIG=a.generated
REUSE=None
MODEL=None
EXPECT=None
CACHE=None
ALLOW_INFER=False

def using_rows(batch):
    left=[]; found={}; dec=zstd.ZstdDecompressor()
    for d in batch:
        tag=(d['id'],d['sha256'])
        row=CACHE.execute('select row from docs where id=? and h=?',tag).fetchone()
        if row:
            z=json.loads(dec.decompress(row[0]))
            for k in ('id','sha256','source','genre','license','country','date','original_text_sha256'):
                if z[k]!=d[k]:raise ValueError('reused annotation metadata drift '+d['id']+' '+k)
            found[d['id']]=z
        else:
            if d['id'] in EXPECT:raise ValueError('required durable cached content missing '+d['id'])
            left.append(d)
    if left:
        if not ALLOW_INFER:raise ValueError('copy-only replay encountered uncached new input')
        if a.NLP is None:a.init('stanza-fast',MODEL)
        for z in GEN_ORIG(left):found[z['id']]=z
    for d in batch:yield found[d['id']]

def init(dbpath,model,by_doc,infer):
    global CACHE,MODEL,EXPECT,ALLOW_INFER
    ALLOW_INFER=infer
    CACHE=sqlite3.connect('file:'+str(dbpath.resolve())+'?mode=ro',uri=True)
    MODEL=model; EXPECT=by_doc
    a.generated=using_rows

def read_index(shards,m):
    ix={}
    for b in m['blocks']:
        p=a.source(b,shards)
        n=0
        for d in s.zlines(p):
            k=d['id'];n+=1
            if k in ix:raise ValueError('duplicate index document '+k)
            ix[k]=(d['sha256'],b['block'])
        if n!=b['documents']:raise ValueError('index count mismatch')
    return ix

def sig(record):return s.HASH(s.dump(record).encode())
def run(fin,primary,ann,out,dbp,models,weights,workers,*,expected_total=50_000_000):
    out.mkdir(exist_ok=True,parents=True);dbp.parent.mkdir(exist_ok=True,parents=True)
    pp=(primary/'clean-manifest.json');ff=(fin/'clean-manifest.json')
    engine=json.loads((ann/'engine-lock.json').read_text())
    marks=json.loads(weights.read_bytes())['stanza-fast']
    if engine.get('engine')!='stanza-fast' or engine['clean_manifest_sha256']!=s.strong(pp) or engine['model_lock']!=marks or tuple(engine['schema'])!=a.T or engine['program_sha256']!=s.strong(Path(a.__file__)) or engine['unformatted_batch_chars']!=a.BATCH_CHARS:raise ValueError('Incompatible original annotation pipeline')
    if sig({k:v for k,v in engine.items() if k!='content_signature'})!=engine['content_signature']:raise ValueError('invalid primary signature')
    m=json.loads(ff.read_bytes());p0=json.loads(pp.read_bytes());reads={b['block']:b for b in p0['blocks']};blocks={b['block']:b for b in m['blocks']}
    if sum(z['preliminary_words'] for z in blocks.values())!=expected_total:raise ValueError('final frozen quota')
    by_doc=read_index(fin,m); orig=read_index(primary,p0)
    expected={i:h for i,(h,b) in by_doc.items() if i in orig and orig[i][0]==h}
    wire={'stage':4,'engine':'stanza-fast','clean_manifest_sha256':s.strong(ff),'model_lock':marks,'program_sha256':s.strong(Path(a.__file__)),'replay_program_sha256':s.strong(Path(__file__)),
          'source_stage2_words':expected_total,'schema':a.T,'unformatted_batch_chars':a.BATCH_CHARS,'compatible_primary_signature':engine['content_signature'],'cacheable_primary_documents':len(expected),'new_inference_documents':len(by_doc)-len(expected)}
    status=sig(wire)
    s.put_json(out/'engine-lock.json',dict(wire,content_signature=status))
    db=sqlite3.connect(dbp);db.execute('pragma journal_mode=WAL');db.execute('pragma synchronous=normal')
    db.execute('create table if not exists lock(key text primary key)');db.execute('create table if not exists docs(id text primary key, h text, row blob)')
    db.execute('create table if not exists input(block integer primary key, sha text)')
    with db:
        k=db.execute('select key from lock').fetchone()
        if not k:db.execute('insert into lock values(?)',(status,))
        elif k[0]!=status:raise ValueError('replay cache frozen input mismatch')
    committed=dict(db.execute('select block,sha from input'));counts=collections.Counter()
    for i in expected:counts[by_doc[i][1]]+=1
    for i,h in db.execute('select id,h from docs'):
        if expected.get(i)!=h:raise ValueError('stale cache entry')
        counts[by_doc[i][1]]-=1
    inference_blocks={b for i,(_,b) in by_doc.items() if i not in expected}
    done={}; busy={}; errors=[]; total_updates=0;z=zstd.ZstdCompressor(level=7);start=time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(workers,initializer=init,initargs=(dbp,models,expected,False),mp_context=mp.get_context('fork')) as workers0, concurrent.futures.ProcessPoolExecutor(1,initializer=init,initargs=(dbp,models,expected,True),mp_context=mp.get_context('fork')) as infer:
        while len(done)<len(blocks):
            for f,blk in list(busy.items()):
                if not f.done():continue
                del busy[f]
                try:
                    k,n,d,t,r,h=f.result();done[n]=h
                    print(s.dump({'canonical_stage4_block':n,'state':k,'ready':len(done),'total':len(blocks),'docs':d,'tokens':t,'elapsed_s':round(time.monotonic()-start,1)}),flush=True)
                except Exception as e:
                    errors.append({'block':blk,'error':str(e)});s.put_json(out/'failure-summary.json',errors);raise
            for rp in sorted(ann.glob('annotations-*.json')):
                r=json.loads(rp.read_bytes()); n=r['block']; cr=committed.get(n)
                if cr is not None:
                    if cr!=r['annotation_sha256']:raise ValueError('cache input was rewritten')
                    continue
                q=ann/rp.with_suffix('.jsonl.zst').name
                if r['signature']!=engine['content_signature'] or r['input_sha256']!=reads[n]['sha256'] or s.strong(q)!=r['annotation_sha256']:raise ValueError('invalid primary annotation checkpoint')
                ds=0;ids=hashlib.sha256()
                with db:
                    for d in s.zlines(q):
                        i=d['id'];h=d['sha256'];ds+=1;ids.update(i.encode()+b'\n')
                        if expected.get(i)!=h:continue
                        if orig[i][1]!=n:raise ValueError('wrong primary chunk binding')
                        db.execute('insert into docs values(?,?,?)',(i,h,z.compress(s.dump(d).encode())))
                        counts[by_doc[i][1]]-=1;total_updates+=1
                    if ds!=r['have_docs'] or ids.hexdigest()!=r['all_ids_sha256']:raise ValueError('primary frame size or ID order moved')
                    db.execute('insert into input values(?,?)',(n,r['annotation_sha256']))
                committed[n]=r['annotation_sha256']
            wanted=[b for b in blocks if counts[b]==0 and b not in done and b not in busy.values()]
            inf_ready=[n for n in wanted if n in inference_blocks]
            if inf_ready and not any(b in inference_blocks for b in busy.values()):
                n=inf_ready[0];busy[infer.submit(a.run_one,fin,out,blocks[n],status)]=n
            fast_ready=[n for n in wanted if n not in inference_blocks]
            n_copy_busy=sum(b not in inference_blocks for b in busy.values())
            for n in fast_ready[:max(0,workers-n_copy_busy)]:busy[workers0.submit(a.run_one,fin,out,blocks[n],status)]=n
            if not busy and not wanted and len(committed)==len(reads) and len(done)!=len(blocks):raise ValueError('final document dependency not satisfied')
            if len(done)<len(blocks):time.sleep(2)
    s.put_json(out/'canonical-stage4-manifest.json',dict(replay=wire,blocks=len(done),verified_documents=len(by_doc),checkpoint_annotations=done,
               newly_inferred_documents=wire['new_inference_documents'],proved_primary_cache_rows=len(expected),elapsed_s=round(time.monotonic()-start,1)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('final','primary','annotations','out','db','models','weights'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--workers',type=int,default=3);x=p.parse_args()
    run(x.final,x.primary,x.annotations,x.out,x.db,x.models,x.weights,x.workers)


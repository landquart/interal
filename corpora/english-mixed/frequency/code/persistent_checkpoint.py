#!/usr/bin/env python3
"""Private durable checkpoint. Annotation frames contain source tokens: never publish them."""
from __future__ import annotations
import argparse,collections,errno,hashlib,io,json,os,shutil,time
from pathlib import Path
import zstandard as zstd
import annotate_stage4 as annotation
import audit_stage5_final as audit
import stage1_build as identity

H=identity.strong
def link_or_copy(src,dest,digest=None):
    if not src.is_file():raise ValueError('missing checkpoint component: '+src.name)
    h=digest or H(src)
    if H(src)!=h:raise ValueError('observed source frame SHA mismatch')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        if H(dest)!=h:raise ValueError('sealed private checkpoint was changed')
        return h
    t=dest.with_name(dest.name+'.tmp')
    try:t.unlink()
    except FileNotFoundError:pass
    try:os.link(src,t)
    except OSError as e:
        if e.errno not in (errno.EXDEV,errno.EPERM,errno.EACCES,errno.EOPNOTSUPP):raise
        with src.open('rb') as r,t.open('xb') as w:shutil.copyfileobj(r,w,1<<20);w.flush();os.fsync(w.fileno())
    if H(t)!=h:raise ValueError('checkpoint read-back mismatch')
    t.replace(dest)
    return h

def certify_annotations(d,r):
    n=0;tokens=0;hh=hashlib.sha256();ids=hashlib.sha256()
    rez=zstd.ZstdDecompressor()
    with d.open('rb') as f,rez.stream_reader(f) as rs:
        for line in io.BufferedReader(rs):
            z=json.loads(line);hh.update(line);ids.update(z['id'].encode()+b'\n')
            n+=1;tokens+=sum(map(len,z['sentences']))
    if (n,tokens,hh.hexdigest(),ids.hexdigest())!=(r['have_docs'],r['annotated_tokens'],r['annotation_jsonl_sha256'],r['all_ids_sha256']):
        raise ValueError('independent annotation frame replay did not reconcile')

def certify_counts(path,r):
    tk=collections.Counter();n=0
    for src,g,fold,l,p,cls,c in identity.zlines(path):
        if type(c)!=int or c<=0:raise ValueError('bad occurrence count')
        tk['tokens']+=c
        if p not in ('PUNCT','SYM'):tk['denominator']+=c
        n+=1
    if n!=r['num_counter_rows'] or any(c!=r['post_totals'][k] for k,c in tk.items()):raise ValueError('count replay discrepancy')

def main():
    a=argparse.ArgumentParser()
    for f in ('inputs','annotation','stage5','counts','out'):a.add_argument('--'+f,type=Path,required=True)
    a.add_argument('--watch',action='store_true');x=a.parse_args();d=x.out
    while not (x.annotation/'engine-lock.json').exists() or not (x.stage5/'stage5-lock.json').exists():time.sleep(2)
    d.mkdir(exist_ok=True,parents=True)
    sa=d/'annotations';sp=d/'patches';sc=d/'counts';si=d/'inputs'
    lock_sha=link_or_copy(x.annotation/'engine-lock.json',sa/'engine-lock.json')
    audit_sha=link_or_copy(x.stage5/'stage5-lock.json',sp/'stage5-lock.json')
    phase=json.loads((sa/'engine-lock.json').read_bytes());classification=json.loads((sp/'stage5-lock.json').read_bytes())
    original_input=link_or_copy(x.inputs/'clean-manifest.json',si/'clean-manifest.json',phase['clean_manifest_sha256'])
    m=json.loads((si/'clean-manifest.json').read_bytes());expected={y['block']:y for y in m['blocks']}
    if classification['annotation_signature']!=phase['content_signature']:raise ValueError('stage5 and annotation checkpoints do not agree')
    current=d/'LATEST.json'
    known=json.loads(current.read_bytes())['blocks'] if current.exists() else {}
    first_test=False
    def seal():
        nonlocal first_test
        updates=0
        for rp in sorted(x.stage5.glob('st5-*.json')):
            j=json.loads(rp.read_bytes());b=j['block'];k=str(b)
            if k in known:continue
            base=f'annotations-{b:04d}';meta=x.annotation/(base+'.json');annotation_file=x.annotation/(base+'.jsonl.zst')
            r=json.loads(meta.read_bytes());a_sha=r['annotation_sha256']
            if r['signature']!=phase['content_signature'] or r['input_sha256']!=expected[b]['sha256'] or a_sha!=j['stage4_sha256'] or j['inputs_signature']!=classification['signature'] or j['id_sequence_sha256']!=r['all_ids_sha256']:raise ValueError('incompatible independent checkpoint')
            link_or_copy(x.inputs/expected[b]['filename'],si/expected[b]['filename'],expected[b]['sha256'])
            sha=link_or_copy(annotation_file,sa/annotation_file.name,a_sha);meta_sha=link_or_copy(meta,sa/meta.name)
            p=j['patch'];c=j['counts'];shadow_sha=link_or_copy(rp,sp/rp.name)
            link_or_copy(x.stage5/p['filename'],sp/p['filename'],p['sha256'])
            link_or_copy(x.counts/c['filename'],sc/c['filename'],c['sha256'])
            certify_annotations(sa/annotation_file.name,r)
            certify_counts(sc/c['filename'],j)
            n=sum(1 for _ in identity.zlines(sp/p['filename']))
            if n!=j['total_applied_reversible_changes']:raise ValueError('patch count discrepancy')
            if not first_test:
                replay=annotation.run_one(si,sa,expected[b],phase['content_signature'])
                if replay[0]!='reused' or replay[-1]!=a_sha:raise ValueError('exact Stage 4 resume failed')
                have=audit.process_one(sa,sp,sc,r,classification['signature'])
                if have!=j:raise ValueError('exact Stage 5 resume failed')
                first_test=True
                identity.put_json(d/'verified-resume.json',{'block':b,'annotation_sha256':a_sha,'count_sha256':c['sha256'],'patch_sha256':p['sha256'],'stage4_resumed_without_model_inference':True,'stage5_resumed_without_recount':True})
            known[k]={'annotation':sha,'annotation_receipt':meta_sha,'stage5_receipt':shadow_sha,'counts':c['sha256'],'patch':p['sha256'],
                      'docs':r['have_docs'],'words':r['preliminary_words'],'tokens':r['annotated_tokens'],'den':j['post_totals']['denominator'],'applied_fixes':n}
            updates+=1
        if not updates:return
        total={k:sum(z[k] for z in known.values()) for k in ('docs','words','tokens','den','applied_fixes')}
        state={'namespace':'private compatible-primary Stage 4+5 checkpoint; final counts pending exact Stage 2 fusion','input_manifest_sha256':original_input,'annotation_lock_sha256':lock_sha,'audit_lock_sha256':audit_sha,
               'fully_verified_blocks':len(known),'totals':total,'blocks':known,'sequence_complete':len(known)==len(expected)}
        identity.put_json(current,state)
        print(identity.dump({'verified_checkpoint_blocks':len(known),'private_manifest_sha256':H(current),**total}),flush=True)
    while True:
        seal()
        if (not x.watch) or len(known)==len(expected):break
        time.sleep(20)
if __name__=='__main__':main()

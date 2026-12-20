#!/usr/bin/env python3
"""Private compact replay of the exact accepted Stage2 selection; no second 50M corpus copy."""
import argparse,collections,hashlib,json,shutil,sqlite3,tempfile
from pathlib import Path
import zstandard as zstd
import stage1_build as base

FROZEN='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4'
class Sink:
    def __init__(self):self.h=hashlib.sha256();self.n=0
    def write(self,b):self.h.update(b);self.n+=len(b);return len(b)
    def flush(self):pass
    def close(self):pass

def freeze(final,primary,release):
    release.mkdir(exist_ok=True,parents=True)
    sm=final/'clean-manifest.json'
    if base.strong(sm)!=FROZEN:raise ValueError('Stage2 acceptance checksum mismatch')
    pm=primary/'clean-manifest.json'; m=json.loads(sm.read_bytes())
    shutil.copyfile(sm,release/'clean-manifest.json')
    cp=zstd.ZstdCompressor(level=7,write_checksum=True);links=release/'final-id-order.jsonl.zst';rs=release/'selected-reserve.jsonl.zst';n=0;new=0;nwords=0;newwords=0
    with zstd.open(links,'wb',cctx=cp) as ix,zstd.open(rs,'wb',cctx=zstd.ZstdCompressor(level=7,write_checksum=True)) as rr:
        for b in m['blocks']:
            q=final/b['filename']
            if base.strong(q)!=b['sha256']:raise ValueError('source block mismatch')
            nn=0
            for d in base.zlines(q):
                nwords+=d['words'];n+=1;nn+=1
                ix.write(base.dump([b['block'],d['id'],d['sha256'],d['words'],d['original_stage1']]).encode()+b'\n')
                if not d['original_stage1']:
                    rr.write(base.dump(d).encode()+b'\n');new+=1;newwords+=d['words']
            if nn!=b['documents']:raise ValueError('frozen length does not match')
    if (new,n,nwords)!=(561,111578,50_000_000):raise ValueError('frozen volume')
    t={'stage2_clean_manifest_sha256':FROZEN,'working_primary_manifest_sha256':base.strong(pm),'documents':n,'preliminary_words':nwords,'retained_primary_documents':n-new,
       'selected_reserve_documents':new,'selected_reserve_words':newwords,'private_artifact_sha256':{u.name:base.strong(u) for u in (links,rs)},
       'private_extra_storage_bytes':links.stat().st_size+rs.stat().st_size,
       'data_handling':'Private selected reserve texts only. Never publish this checkpoint or source-derived rows. Share only aggregate proof and code.'}
    base.put_json(release/'replay-receipt.json',t);return t

def replay(primary,release,work,out):
    r=json.loads((release/'replay-receipt.json').read_bytes());m=json.loads((release/'clean-manifest.json').read_bytes())
    if base.strong(release/'clean-manifest.json')!=FROZEN or base.strong(primary/'clean-manifest.json')!=r['working_primary_manifest_sha256']:
        raise ValueError('wrong frozen input')
    for f,h in r['private_artifact_sha256'].items():
        if base.strong(release/f)!=h:raise ValueError('bad private recipe input')
    stream=list(base.zlines(release/'final-id-order.jsonl.zst'));targets={i:(h,n,p) for b,i,h,n,p in stream}
    if len(targets)!=len(stream) or len(stream)!=m['primary_kept']+m['selected_summary']['reserve_chosen']:raise ValueError('coverage absent')
    tmp=Path(tempfile.mkdtemp(prefix='verify-selected-stage2-',dir=work));db=sqlite3.connect(tmp/'blocks.sqlite')
    db.execute('create table docs(id text primary key, b blob)');small=zstd.ZstdCompressor(level=4)
    for p in (primary/'clean-manifest.json',release/'selected-reserve.jsonl.zst'):
        srcs=[primary/b['filename'] for b in json.loads(p.read_bytes())['blocks']] if p.suffix=='.json' else [p]
        with db:
            for s in srcs:
                for d in base.zlines(s):
                    ident=d['id'];x=targets.get(ident)
                    if x is None:continue
                    if x!=(d['sha256'],d['words'],d['original_stage1']):raise ValueError('incompatible document identity')
                    db.execute('insert into docs values(?,?)',(ident,small.compress(base.dump(d).encode())))
    if db.execute('select count(*) from docs').fetchone()[0]!=len(stream):raise ValueError('missing selected documents')
    cache=zstd.ZstdDecompressor();cc=zstd.ZstdCompressor(level=6,write_checksum=True);p0=0;docs=0;words=0;hashes={};directory=out
    if directory:directory.mkdir(exist_ok=True,parents=True)
    for b in m['blocks']:
        sink=Sink();jsonl=hashlib.sha256();n=0;nt=b['documents'];kw=0
        target=directory/b['filename'] if directory else None
        raw=target.open('wb') if target else sink
        with cc.stream_writer(raw,closefd=False) as fd:
            for ix,i,h,w,o in stream[p0:p0+nt]:
                if ix!=b['block']:raise ValueError('wrong document sequence')
                x=db.execute('select b from docs where id=?',(i,)).fetchone()
                raw0=cache.decompress(x[0])+b'\n';jsonl.update(raw0)
                fd.write(raw0);n+=1;kw+=w
        if directory:raw.close()
        zsh=base.strong(target) if target else sink.h.hexdigest()
        if zsh!=b['sha256'] or jsonl.hexdigest()!=b['jsonl_sha256'] or n!=nt or kw!=b['preliminary_words']:
            raise ValueError('frozen replay result is not byte-identical at block '+str(b['block']))
        hashes[str(b['block'])]=zsh;p0+=n;docs+=n;words+=kw
    db.close()
    if docs!=r['documents'] or p0!=len(stream) or words!=r['preliminary_words']:raise ValueError('complete volumes not reconciled')
    if directory:shutil.copyfile(release/'clean-manifest.json',directory/'clean-manifest.json')
    # Only the just-created temporary local DB is removed. No user or source artifacts are deleted.
    shutil.rmtree(tmp)
    return {'verified_blocks':len(hashes),'verified_documents':docs,'verified_words':words,'replayed_compressed_and_uncompressed_shas_exact':True,
            'selected_reserve_documents':r['selected_reserve_documents'],'selected_reserve_words':r['selected_reserve_words'],
            'retained_primary_documents':r['retained_primary_documents'],'private_extra_bytes':r['private_extra_storage_bytes'],'stage2_manifest_sha256':FROZEN,
            'real_recovery_without_full_source_refetch':True,'release_contents_not_redistributed':True}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['freeze','verify','materialize'])
    for k in ('primary','pack'):a.add_argument('--'+k,type=Path,required=True)
    for k in ('final','work','report','output'):a.add_argument('--'+k,type=Path)
    x=a.parse_args()
    if x.action=='materialize' and x.output is None:raise ValueError('materialize needs --output')
    o=freeze(x.final,x.primary,x.pack) if x.action=='freeze' else replay(x.primary,x.pack,x.work,x.output if x.action=='materialize' else None)
    if x.report:base.put_json(x.report,o)
    print(base.dump({k:v for k,v in o.items() if k!='private_artifact_sha256'}),flush=True)


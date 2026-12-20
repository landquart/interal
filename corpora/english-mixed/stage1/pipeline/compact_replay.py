#!/usr/bin/env python3
"""Compact private reproducibility ledger: sufficient to repeat final whole-document selection, without redistributing the unused texts. Compare upstream pre-admission and near-duplicate decisions with the full-source replay in qa."""
import argparse,collections,hashlib,io,json,sqlite3
from pathlib import Path
import zstandard as zstd
import build as b

def rowid(i,flag):
    return flag+':'+b.HASH(b.SEEDBYTES+b'\0'+i.encode())
def identity(db):
    h=hashlib.sha256()
    for i,src,g,w,s,site,auth,c,od in db.execute('select id,source,genre,words,text_hash,site,authors,country,ordinal from docs order by id'):
        h.update(b.dump([i,src,g,s,w,site,json.loads(auth),c,od]).encode()+b'\n')
    return h.hexdigest()
def freeze(corpus,dbpath,supp):
    supp.mkdir(parents=True,exist_ok=True)
    pub=set(d['id'] for d in b.zlines(corpus));db=sqlite3.connect('file:'+str(dbpath.resolve())+'?mode=ro',uri=True); dec=zstd.ZstdDecompressor()
    p=supp/'eligible-surplus-metadata.jsonl.zst';count=0
    with zstd.open(p,'wb',cctx=zstd.ZstdCompressor(level=12,write_checksum=True)) as out:
        for i,src,g,w,hh,nh,site,a,c,od,blob in db.execute('select id,source,genre,words,text_hash,normhash,site,authors,country,ordinal,blob from docs order by id'):
            if i in pub:continue
            if rowid(i,od[0])!=od:raise ValueError('rank not derivable')
            par=json.loads(dec.decompress(blob)).get('thread_id') if g=='forum' else None
            out.write(b.dump([i,src,g,w,hh,nh,site,json.loads(a),c,od[0],par]).encode()+b'\n');count+=1
    receipt={'ledger_filename':p.name,'ledger_sha256':b.strong(p),'ledger_size_bytes':p.stat().st_size,'surplus_metadata_documents':count,'published_documents':len(pub),
           'published_sha256':b.strong(corpus),'eligible_pool_identity_sha256':identity(db),'record_columns':['id','source','genre','words','text_sha256','normalized_text_sha256','publisher_site','attributed_authors','known_country','sort_group','forum_thread_id'],
           'cross_source_near_quarantine':list(db.execute('select id,retained_id,mode from overlap_result order by id')),
           'scope':'Nonselected records contain metadata and hashes only, no text. Permits independent deterministic reselection and verification of published bytes. Language/near-copy decisions on nonselected texts must be regenerated from the original source inputs if needed.'}
    b.put_json(supp/'compact-receipt.json',receipt);return {k:v for k,v in receipt.items() if k not in ('cross_source_near_quarantine','record_columns','scope')}
class Digest:
    def __init__(self):self.h=hashlib.sha256();self.n=0
    def write(self,d):self.h.update(d);self.n+=len(d);return len(d)
    def flush(self):pass
    def close(self):pass
def replay(corpus,supp,dbpath,out):
    r=json.loads((supp/'compact-receipt.json').read_text());ledger=supp/r['ledger_filename']
    if b.strong(ledger)!=r['ledger_sha256'] or b.strong(corpus)!=r['published_sha256']:raise ValueError('input SHA mismatch')
    if dbpath.exists():raise ValueError('use a new empty metadata database')
    db=sqlite3.connect(dbpath);b.rows_db(db);db.execute('create table overlap_result(id text primary key,retained_id text,mode text)');z=zstd.ZstdCompressor()
    real=set(); sink=Digest(); canonical=hashlib.sha256();prev=None
    with db,zstd.ZstdCompressor(level=8,threads=0,write_checksum=True).stream_writer(sink,closefd=False) as w:
        for d in b.zlines(corpus):
            i,src,g,n,tt=d['id'],d['source'],d['genre'],d['words'],d['text']
            if i in real or b.HASH(tt.encode())!=d['sha256'] or b.wordcount(tt)!=n:raise ValueError('invalid published doc')
            od=b.rank(d);sort=(g,od,i)
            if prev is not None and sort<=prev:raise ValueError('release order')
            prev=sort
            db.execute('insert into docs values(?,?,?,?,?,?,?,?,?,?,?)',(i,src,g,n,d['sha256'],b.HASH(b.normalized(tt).encode()),b.site(d),b.dump(b.author_keys(d)),d['country'],od,z.compress(b.dump({'thread_id':d.get('thread_id')}).encode())))
            real.add(i);raw=b.dump(d).encode()+b'\n';w.write(raw);canonical.update(raw)
        w.flush(zstd.FLUSH_FRAME)
    if sink.h.hexdigest()!=r['published_sha256']:raise ValueError('serialization bytes')
    count=0
    with db:
        for i,src,g,n,hh,nh,site,a,c,flag,par in b.zlines(ledger):
            if type(n)!=int or n<=0 or (g=='forum' and not par):raise ValueError('metadata format')
            db.execute('insert into docs values(?,?,?,?,?,?,?,?,?,?,?)',(i,src,g,n,hh,nh,site,b.dump(a),c,rowid(i,flag),z.compress(b.dump({'thread_id':par}).encode())));count+=1
        db.executemany('insert into overlap_result values(?,?,?)',r['cross_source_near_quarantine'])
    h=identity(db)
    if h!=r['eligible_pool_identity_sha256'] or count!=r['surplus_metadata_documents'] or len(real)!=r['published_documents']:raise ValueError('admitted pool')
    chosen,report=b.choose(db,b.TARGET)
    if real!=chosen or any(v['shortfall'] for v in report.values()):raise ValueError('IDs differ')
    result={'published_unique_documents':len(real),'verified_words':sum(x['word_count'] for x in report.values()),'eligible_pool_documents':len(real)+count,
      'surplus_metadata_documents':count,'reselected_same_ids_and_order':True,'serialization_byte_identical':True,'sha256_compressed':sink.h.hexdigest(),'sha256_jsonl':canonical.hexdigest(),
      'near_quarantine_entries':len(r['cross_source_near_quarantine']),'eligible_pool_identity_sha256':h,'scope':r['scope']}
    b.put_json(out,result);return result
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('command',choices=['freeze','replay']);a.add_argument('--corpus',required=True,type=Path);a.add_argument('--db',type=Path,required=True);a.add_argument('--support',required=True,type=Path);a.add_argument('--out',type=Path);x=a.parse_args()
    print(json.dumps(freeze(x.corpus,x.db,x.support) if x.command=='freeze' else replay(x.corpus,x.support,x.db,x.out),sort_keys=True))

#!/usr/bin/env python3
"""Count complete exact final-document matches including those awaiting their final block boundary."""
import argparse,collections,datetime,hashlib,io,json,sqlite3
from pathlib import Path
import zstandard as zstd

def run(work,final):
    cache=work/'stage4/cache/cache.sqlite';anno=work/'stage4/fast'
    h=json.loads((anno/'engine-lock.json').read_bytes())
    m=json.loads((final/'clean-manifest.json').read_bytes())
    if hashlib.file_digest((final/'clean-manifest.json').open('rb'),'sha256').hexdigest()!=h['clean_manifest_sha256']:raise ValueError('final input changed')
    ids=set();c=collections.Counter();z=zstd.ZstdDecompressor()
    with sqlite3.connect('file:'+str(cache)+'?mode=ro',timeout=6,uri=True) as db:
        db.execute('BEGIN')
        if db.execute('select key from lock').fetchone()[0]!=h['content_signature']:raise ValueError('different cache signature')
        for ident,g,data in db.execute('select id,h,row from docs'):
            # Validated frames' canonical JSON places preliminary metadata before sentence arrays.
            with z.stream_reader(io.BytesIO(data)) as rd:small=rd.read(4096)
            stop=small.find(b',"sentences":')
            if stop>0:d=json.loads(small[:stop]+b'}')
            else:
                d=json.loads(z.decompress(data))
                if d['sha256']!=g:raise ValueError('full primary frame equality changed')
            if d['id']!=ident or ident in ids or not d['preliminary_words']>0:raise ValueError('primary binding drift')
            ids.add(ident);c['primary_documents']+=1;c['primary_words']+=d['preliminary_words']
    ready={int(r.stem.split('-')[-1]) for r in anno.glob('annotations-*.json')}
    for b in m['blocks']:
        if b['block'] not in ready or b['block']>len(m['blocks']):continue
        with zstd.open(final/b['filename'],'rt',encoding='utf-8') as fp:
            for d in map(json.loads,fp):
                if d.get('original_stage1',True):continue
                if d['id'] in ids:raise ValueError('new reserve counted twice')
                ids.add(d['id']);c['newly_inferred_reserve_documents']+=1;c['newly_inferred_reserve_words']+=d['words']
    sum0=c['primary_words']+c['newly_inferred_reserve_words']
    if sum0>50_000_000 or len(ids)>111578:raise ValueError('scope bug')
    print(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'total_words_with_exact_final_document_annotation':sum0,'total_documents_with_exact_final_document_annotation':len(ids),'fraction_of_50M':sum0/50_000_000,
        'complete_canonical_blocks':len(ready),**c},sort_keys=True))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('work',type=Path);a.add_argument('final',type=Path);x=a.parse_args();run(x.work,x.final)


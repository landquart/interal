#!/usr/bin/env python3
"""Seal raw exact source rows for all recorded national lookup heads once."""
import argparse, base64, gzip, hashlib, json, os, re, tempfile
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require

CACHE_FILES={'en':'en-exact-external.jsonl','de':'de-native-exact-external.jsonl','ru':'ru-exact-external.jsonl'}
SOURCE_PINS={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
             'de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',
             'ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}

def build(l,dump,locators,out):
    expected=SOURCE_PINS[l]
    require(digest(dump)==expected,'source snapshot changed '+l)
    wants={}
    for head in load(locators):
        require(head['language']==l and head['source']['sha256']==expected,'locator snapshot mismatch '+l)
        for hit in head['entry_hits']:
            n=hit['line']; value=(hit['sha256'],hit['word'],hit['pos'])
            require(n not in wants or wants[n]==value,'physical source line has competing locators')
            wants[n]=value
    found=set()
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmpfn=Path(tmp)/'rows.gz'
        with gzip.open(dump,'rb') as cursor, gzip.GzipFile(filename='',fileobj=tmpfn.open('wb'),mode='wb',mtime=0) as writer:
            for i,line in enumerate(cursor,1):
                if i not in wants: continue
                want=wants[i]; raw=line.rstrip(b'\r\n')
                got=hashlib.sha256(raw).hexdigest();obj=json.loads(raw)
                require((got,obj['word'],obj['pos'])==want and obj['lang_code']==l,'source row check '+str(i))
                writer.write((canon(dict(source_sha256=expected,line=i,raw_sha256=got,
                                         raw_base64=base64.b64encode(raw).decode('ascii')))+'\n').encode())
                found.add(i)
                if len(found)==len(wants): break
        require(set(wants)==found,'missing physical rows')
        os.replace(tmpfn,out)
    return dict(dictionary_sha256=expected,locator_sha256=digest(locators),output_sha256=digest(out),
                physical_rows=len(found),language=l,file=out.name)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('lane',choices=SOURCE_PINS);p.add_argument('source_dump',type=Path)
    p.add_argument('locator_directory',type=Path);p.add_argument('out_directory',type=Path);a=p.parse_args()
    l=a.lane;d=a.out_directory;d.mkdir(parents=True,exist_ok=True)
    r=build(l,a.source_dump,a.locator_directory/CACHE_FILES[l],d/f'{l}-physical-rows.jsonl.gz')
    (d/f'{l}-manifest.json').write_text(canon(r)+'\n')
    print(canon(r))

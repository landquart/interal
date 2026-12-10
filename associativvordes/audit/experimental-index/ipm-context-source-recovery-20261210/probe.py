#!/usr/bin/env python3
"""Check the real source archives, without treating another release as the
original. A successful response proves availability, not corpus identity.

Only publisher endpoints are requested. For the historical subtitle sources,
probe the tokenized XML and parsed corpus routes. A Range request consumes
only a few bytes even if a server ignores Range. No content is published.
"""
import argparse, concurrent.futures as cf, hashlib, json, pathlib, re, urllib.request as U, urllib.error as E, zipfile, io, lzma, collections
BASE='https://object.pouta.csc.fi/OPUS-OpenSubtitles'
PAIRS=((2016,'en'),(2016,'es'),(2016,'it'),(2018,'de'),(2018,'en'),(2018,'es'),(2018,'fr'),(2018,'it'),(2018,'ru'))
RNC='https://raw.githubusercontent.com/ssharoff/ssharoff.github.io/49cd2ac2ee339bfa6fde4ad170e07d5a1211d419/frqc/ru/rnc-orig.out.lpos-clean2-biwt.tsv.xz'
RNC_OLD='5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827'
def get(url,method='GET',headers=None,n=4):
    req=U.Request(url,method=method,headers={'User-Agent':'Interal source reproducibility audit/1.0',**(headers or {})})
    try:
        with U.urlopen(req,timeout=22) as r:
            return dict(url=url,final_url=r.url,status=r.status,headers={k.lower():v for k,v in r.headers.items()},data=r.read(n) if method!='HEAD' else b'')
    except E.HTTPError as e:return dict(url=url,final_url=e.url,status=e.code,headers={},data=b'',error=str(e))
    except Exception as e:return dict(url=url,status=None,headers={},data=b'',error=repr(e))
def public(z):
    h=z['headers'];return {k:v for k,v in z.items() if k not in ('headers','data')}|{'content_length':h.get('content-length'),'content_range':h.get('content-range'),'etag':h.get('etag'),'last_modified':h.get('last-modified'),'content_type':h.get('content-type'),'magic_hex':z['data'][:8].hex()}
def probe(task):
    year,l,fmt=task
    url=f'{BASE}/v{year}/{fmt}/{l}.zip'
    head=get(url,'HEAD')
    z=get(url,headers={'Range':'bytes=0-7'},n=8)
    return dict(year=year,language=l,format=fmt,head=public(head),range_probe=public(z),
                zip_signature=z['data'][:4] in (b'PK\x03\x04',b'PK\x05\x06',b'PK\x07\x08'),
                exact_historical_selection_verified=False)
def rnc(out,old):
    # The current public mirror is a candidate for the *same* filtered
    # publisher export. Compare bytes and every row against the locked
    # historical artifact; do not infer missing lemmas from a newer corpus.
    z=get(RNC,n=20_000_001)
    result=public(z)
    if z['status']!=200 or len(z['data'])>20_000_000:
        result.update(complete_raw_recovered=False,exact_historical_identity=False)
        return result
    raw=z['data'];pin=hashlib.sha256(raw).hexdigest()
    result.update(bytes=len(raw),sha256=pin,old_sha256=RNC_OLD,byte_identical=pin==RNC_OLD)
    try:
        current=lzma.decompress(raw);previous=lzma.decompress(old)
        result.update(decompressed_sha256=hashlib.sha256(current).hexdigest(),
                      historical_decompressed_sha256=hashlib.sha256(previous).hexdigest(),
                      native_rows=len(current.splitlines()),historical_rows=len(previous.splitlines()),
                      exact_historical_identity=current==previous,complete_raw_recovered=False,
                      underlying_unfiltered_document_counts_recovered=False)
        # Compare typed record keys even when ordering or compression differs.
        def rows(b):
            d={}
            for line in b.decode('utf-8-sig').splitlines():
                x=line.split('\t')
                if len(x)<2 or not x[1].isdigit():continue
                if x[0] in d:raise ValueError('duplicate label')
                d[x[0]]=tuple(x[1:])
            return d
        a,b=rows(previous),rows(current)
        result.update(old_typed_labels=len(a),mirror_typed_labels=len(b),new_labels=len(set(b)-set(a)),
                      missing_old_labels=len(set(a)-set(b)),changed_common_rows=sum(a[k]!=b[k] for k in set(a)&set(b)),
                      same_typed_rows=a==b)
    except Exception as e:result.update(compare_error=repr(e),complete_raw_recovered=False)
    return result
def main(a):
    old=a.rnc.read_bytes()
    if hashlib.sha256(old).hexdigest()!=RNC_OLD:raise ValueError('historical RNC artifact hash')
    a.out.mkdir(parents=True,exist_ok=False)
    with cf.ThreadPoolExecutor(max_workers=9) as ex:
        probes=list(ex.map(probe,[(year,l,fmt) for year,l in PAIRS for fmt in ('xml','parsed')]))
    report=dict(subtitle_probes=probes,subtitle_source_count=len(PAIRS),
                accessible_tokenized_archives=sum(p['zip_signature'] and p['format']=='xml' for p in probes),
                accessible_parsed_archives=sum(p['zip_signature'] and p['format']=='parsed' for p in probes),
                source_publisher_selection_rule='first file per directory; original program also silently skips malformed files and filters words',
                exact_selected_document_manifest_recovered=False,
                rnc_mirror=rnc(a.out,old),
                spanish_gigaword=dict(source='LDC2011T12',catalog='https://catalog.ldc.upenn.edu/LDC2011T12',
                    public_aggregate='https://www.openslr.org/21/',original_text_not_in_public_aggregate=True,
                    licensed_original_text_recovered=False),
                source_replacement_authorized=False,production_changed=False,complete=False)
    (a.out/'source-access.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print('SOURCE_ACCESS',json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--rnc',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path)
    main(p.parse_args())

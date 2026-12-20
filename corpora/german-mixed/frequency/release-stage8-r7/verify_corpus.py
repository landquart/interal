#!/usr/bin/env python3
"""Verify authorized local German R7 Zstandard JSONL, or assemble exact known parts.

Requires Python 3.11+ and zstandard (tested 0.25.0). No network or default writes.
This is an integrity check, not permission to acquire or distribute source texts.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zstandard as Z

VARIANTS = {'portable': {'bytes': 148248653,
              'compressed_sha256': '8d04b224b59551c08f9f520f607aaca56af3f396ff1f2a146311151ad9db0ce1',
              'decoded_sha256': '1b9b9d2fba03b0881f3097936fcd461db640da0da19bbe9338d0a49d92c4ab75',
              'documents': 539977,
              'frames_in_order': ((147918225,
                                   '99147759e68f105f812674e35ea2de5275752259d9119a88ebe5f13fefacd090'),
                                  (96472, '6e662fc54efaf825791e0ff298ab5c0367eaa457f98fd637396168b06006eeaf'),
                                  (5532, 'a4af6ca80437b63ecc767668a4213a7bfa02fb2178f5331fd7df97f88c6a5fdf'),
                                  (158608,
                                   '336c21efd893b747981751984f4dccba697f57ae033b452d98c57019ae6b119e'),
                                  (45326, '0e3e4b9f46e3a827d616d6cebfed049bab183b782812c871830393ee45f5b981'),
                                  (24490,
                                   '2b7d914ae1e04566e2edb8688490c64f13c417b851b7b3c3a584b2c55f8f4ac3')),
              'genre_documents': {'discussion': 464597,
                                  'encyclopedia': 11925,
                                  'fiction': 2252,
                                  'news': 29502,
                                  'science_official': 7607,
                                  'speech': 24094},
              'genre_words': {'discussion': 10000000,
                              'encyclopedia': 5000000,
                              'fiction': 3616427,
                              'news': 10000000,
                              'science_official': 5000000,
                              'speech': 10000000},
              'preliminary_words': 43616427},
 'restricted_local': {'bytes': 149439151,
                      'compressed_sha256': '4f959e88b0952347322d633a40093241864460e2f9970401eb0db85d072b31cb',
                      'decoded_sha256': '81ed429042b593a6e9bda436092283cae93a13eae66263943703e2f16984655f',
                      'documents': 540094,
                      'frames_in_order': ((147918225,
                                           '99147759e68f105f812674e35ea2de5275752259d9119a88ebe5f13fefacd090'),
                                          (96472,
                                           '6e662fc54efaf825791e0ff298ab5c0367eaa457f98fd637396168b06006eeaf'),
                                          (5532,
                                           'a4af6ca80437b63ecc767668a4213a7bfa02fb2178f5331fd7df97f88c6a5fdf'),
                                          (489226,
                                           'ae66a9d032a4e7b01f9bb34e083551b80b505df41753c85b7cb254fc9efc3185'),
                                          (36558,
                                           'dd574337c7f4e110c2e6084937c3bd4e4bf80ee2ad67b18d95eb834f28ba67ca'),
                                          (158608,
                                           '336c21efd893b747981751984f4dccba697f57ae033b452d98c57019ae6b119e'),
                                          (45326,
                                           '0e3e4b9f46e3a827d616d6cebfed049bab183b782812c871830393ee45f5b981'),
                                          (24490,
                                           '2b7d914ae1e04566e2edb8688490c64f13c417b851b7b3c3a584b2c55f8f4ac3'),
                                          (129363,
                                           'c5b0e656bc97a762cba3d34a4fa401b31ebd6e90665ab0dd9c9a72f0becc70f7'),
                                          (535351,
                                           'f525631966897301a2636a847eaef4c027d2befa4f0f67c7b19370931352a51d')),
                      'genre_documents': {'discussion': 464597,
                                          'encyclopedia': 11925,
                                          'fiction': 2369,
                                          'news': 29502,
                                          'science_official': 7607,
                                          'speech': 24094},
                      'genre_words': {'discussion': 10000000,
                                      'encyclopedia': 5000000,
                                      'fiction': 4118198,
                                      'news': 10000000,
                                      'science_official': 5000000,
                                      'speech': 10000000},
                      'preliminary_words': 44118198}}

CHUNK = 1 << 20

class VerifyError(Exception):
    pass

def need(ok, message):
    if not ok:
        raise VerifyError(message)

def segment(src, length, dig, dst=None):
    h = hashlib.sha256()
    while length:
        data = src.read(min(length, CHUNK))
        need(data, 'truncated compressed part')
        h.update(data)
        dig.update(data)
        if dst is not None:
            dst.write(data)
        length -= len(data)
    return h.hexdigest()

def validate(file, spec, variant):
    h = hashlib.sha256()
    with file.open('rb') as src:
        before = os.fstat(src.fileno())
        need(before.st_size == spec['bytes'], 'archive byte size does not match')
        for pos, (n, expected) in enumerate(spec['frames_in_order'], 1):
            need(segment(src, n, h) == expected, f'compressed part {pos} hash mismatch')
        need(not src.read(1) and h.hexdigest() == spec['compressed_sha256'], 'archive SHA-256 mismatch')
        src.seek(0)
        decoded = hashlib.sha256()
        ids, norms = set(), set()
        docs, words = Counter(), Counter()
        with Z.ZstdDecompressor().stream_reader(src, read_across_frames=True, closefd=False) as z, io.BufferedReader(z) as raw:
            for n, line in enumerate(raw, 1):
                decoded.update(line)
                try:
                    row = json.loads(line)
                    ident, norm, genre, count = (row[k] for k in ('id', 'normalized_sha256', 'category', 'word_count'))
                    need(isinstance(ident,str) and ident and isinstance(norm,str) and len(norm)==64 and type(count) is int and count>0 and genre in spec['genre_words'], f'invalid corpus record at ordinal {n}')
                    norm = bytes.fromhex(norm)
                    need(len(norm)==32, f'invalid corpus record at ordinal {n}')
                    ident = hashlib.sha256(ident.encode('utf-8')).digest()
                except (KeyError, TypeError, ValueError, UnicodeError):
                    raise VerifyError(f'invalid corpus record at ordinal {n}') from None
                need(ident not in ids, f'duplicate document ID at ordinal {n}')
                need(norm not in norms, f'duplicate normalized document SHA-256 at ordinal {n}')
                ids.add(ident)
                norms.add(norm)
                docs[genre] += 1
                words[genre] += count
        after = os.fstat(src.fileno())
        need((after.st_size,after.st_mtime_ns,after.st_ctime_ns)==(before.st_size,before.st_mtime_ns,before.st_ctime_ns), 'archive changed during verification')
    need(dict(docs) == spec['genre_documents'] and dict(words) == spec['genre_words'], 'genre counts mismatch')
    need(sum(docs.values()) == spec['documents'] and sum(words.values()) == spec['preliminary_words'], 'aggregate counts mismatch')
    if 'decoded_sha256' in spec:
        need(decoded.hexdigest()==spec['decoded_sha256'], 'decompressed JSONL SHA-256 mismatch')
    return {'verified':True,'edition':'R7','variant':variant,'bytes':before.st_size,'compressed_sha256':h.hexdigest(),
            'decoded_sha256':decoded.hexdigest(),'verified_ordered_compressed_parts':len(spec['frames_in_order']),
            'documents':sum(docs.values()),'preliminary_words':sum(words.values()),'documents_by_genre':dict(docs),
            'preliminary_words_by_genre':dict(words),'duplicate_document_ids':0,'duplicate_normalized_document_hashes':0,
            'preliminary_counts_not_IPM_denominator':True}

def assemble(parts, dest, spec, variant):
    need(len(parts)==len(spec['frames_in_order']), 'wrong number of explicit ordered parts')
    need(not os.path.lexists(dest), 'destination already exists; no overwrite')
    for pos,(p,(n,_)) in enumerate(zip(parts,spec['frames_in_order']),1):
        need(p.is_file() and p.stat().st_size==n, f'missing or wrong-size part {pos}')
    h = hashlib.sha256()
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.r7-corpus-',delete=False) as out:
            temp = Path(out.name)
            if os.name=='posix':
                os.fchmod(out.fileno(),0o600)
            for pos,(p,(n,sha)) in enumerate(zip(parts,spec['frames_in_order']),1):
                with p.open('rb') as src:
                    need(segment(src,n,h,out)==sha and not src.read(1), f'part {pos} SHA-256 or size mismatch')
            need(h.hexdigest()==spec['compressed_sha256'],'assembled archive SHA-256 mismatch')
            out.flush()
            os.fsync(out.fileno())
        result=validate(temp,spec,variant)
        os.link(temp,dest)
        return result|{'reconstructed':True,'binary_concatenation_without_reencoding':True}
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_subparsers(dest='mode',required=True)
    for name in ('verify','describe','assemble'):
        q=modes.add_parser(name)
        q.add_argument('variant',choices=VARIANTS)
        if name=='verify':
            q.add_argument('archive',type=Path)
        if name=='assemble':
            q.add_argument('--out',type=Path,required=True)
            q.add_argument('parts',type=Path,nargs='+')
    a=p.parse_args()
    s=VARIANTS[a.variant]
    try:
        if a.mode=='describe':
            result={'edition':'R7','variant':a.variant,**s}
        elif a.mode=='verify':
            result=validate(a.archive,s,a.variant)
        else:
            result=assemble(a.parts,a.out,s,a.variant)
    except VerifyError as e:
        p.exit(2,f'R7 verification failed: {e}\n')
    except (OSError,Z.ZstdError,ValueError,TypeError):
        p.exit(2,'R7 verification failed: unreadable, malformed, or unavailable local input/output.\n')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    main()

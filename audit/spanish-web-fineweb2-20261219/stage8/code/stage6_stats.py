"""Corpus token accounting and exact per-million arithmetic for Spanish Stage 6."""
from collections import Counter
import hashlib, functools, io, re, unicodedata
from pathlib import Path
import orjson as j, zstandard as z

DENOM_EXCLUDED={'PUNCT','SYM'}
PUBLIC_POS={'ADJ','ADP','ADV','AUX','CCONJ','DET','INTJ','NOUN','NUM','PART','PRON','SCONJ','VERB'}
TOKEN=re.compile(r"[^\W\d_]+(?:[-'’ ][^\W\d_]+)*\Z",re.UNICODE)
@functools.lru_cache(maxsize=200000)
def fold(lemma):
    return unicodedata.normalize('NFC',lemma).lower()
def half_even_micro_ipm(n,d):
    assert isinstance(n,int) and isinstance(d,int) and 0<=n<=d and d>0
    q,r=divmod(n*10**12,d)
    return q+(2*r>d or (2*r==d and q%2!=0))
def formatted_micro(x):return f'{x//10**6}.{x%10**6:06d}'
def disposition(l,p,surface,heads):
    if p in DENOM_EXCLUDED:return 'nonword'
    if p not in PUBLIC_POS:return 'pos-outside-list'
    if len(l)>70 or not TOKEN.fullmatch(l):return 'not-a-lexical-form'
    if len(surface)>120 or '@' in surface or '://' in surface:return 'unsafe-raw-form'
    if l in heads:return 'observed-dictionary-head'
    return 'unconfirmed-head'

class Tally:
    def __init__(self,heads):
        self.by=Counter();self.tot=Counter();self.den=Counter();self.heads=heads
    def add(self,key,txt,ss):
        h=hashlib.blake2b(str(key).encode(),digest_size=2,person=b'ES-stage7').digest()[0]&1
        for sn in ss:
            for a,b,ws in sn:
                for w,l,p,f in ws:
                    surface=w or txt[a:b]; l=fold(l or surface)
                    c=disposition(l,p,surface,self.heads);self.tot[c]+=1
                    if p in DENOM_EXCLUDED:continue
                    self.den[h]+=1
                    # Keep candidate lexemes separate; do not export an unconfirmed key automatically.
                    if c in {'observed-dictionary-head','unconfirmed-head'}:
                        self.by[h,l,p,c]+=1
    def save(self,p,first,last,archive_sha,overlay_sha,expected_units):
        assert sum(self.tot.values())==expected_units
        assert sum(self.den.values())+self.tot['nonword']==expected_units
        assert sum(self.by.values())==self.tot['observed-dictionary-head']+self.tot['unconfirmed-head']
        tx=p.with_name(p.name+'.tmp')
        hdr=dict(schema='es.stage6.count-chunk.v1',first=first,last=last,archive_sha256=archive_sha,overlay_sha256=overlay_sha,denominator=[self.den[x] for x in (0,1)],units=expected_units,dispositions=dict(self.tot))
        with z.ZstdCompressor(level=7).stream_writer(tx.open('wb')) as f:
            f.write(j.dumps(hdr)+b'\n')
            for (h,l,p0,c),n in sorted(self.by.items()):f.write(j.dumps([h,l,p0,c,n])+b'\n')
        tx.replace(p)
def checksum(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def chunks(files,stage4,overlay):
    by=Counter(); status=Counter(); den=[0,0]; previous=-1; units=0
    for p,a,o in zip(files,stage4,overlay,strict=True):
        subtotal=0
        with z.open(p,'rb') as src:
            f=io.BufferedReader(src);h=j.loads(next(f))
            assert h['first']==previous+1 and h['last']==a['last'] and h['first']==a['first']
            previous=h['last']
            assert h['archive_sha256']==a['sha256'] and h['overlay_sha256']==o['patch_sha256']
            for i,n in enumerate(h['denominator']):den[i]+=n
            status.update(h['dispositions']);units+=h['units']
            last=None
            for line in f:
                h0,l,p0,c,n=j.loads(line);k=(h0,l,p0,c)
                assert n>0 and (last is None or k>last)
                last=k;by[k]+=n;subtotal+=n
            assert subtotal==sum(h['dispositions'].get(x,0) for x in ('observed-dictionary-head','unconfirmed-head'))
    assert sum(den)+status['nonword']==units and sum(status.values())==units
    return by,den,status,units,previous

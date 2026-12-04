"""Frozen BNC linked-document and exact raw wordform/POS lower witnesses; diagnostics only."""
import gzip,json,lzma,re
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from html import unescape
from scan_pos import PINS,digest,WORDS,ATTR
from argparse import ArgumentParser
argv=ArgumentParser(description=__doc__)
for a in ("source-dir","work","out"):argv.add_argument("--"+a,type=Path,required=True)
args=argv.parse_args()
R=args.source_dir
W=args.work
for k,f in {'xml':'2554.zip','raw':'bnc-clean2.num','lookup':'en_lemma_lookup.json.gz'}.items():
    assert digest(R/f)==PINS[k]
assert digest(R/'bnc-doc.num.xz')=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
def load(name,pin=None):
    raw=gzip.decompress((W/(name+'.jsonl.gz')).read_bytes())
    meta=json.loads((W/(name+'-receipt.json')).read_bytes())
    assert sha256(raw).hexdigest()==(pin or meta['output_sha256'])==meta['output_sha256']
    return list(map(json.loads,raw.splitlines())),meta
a,_=load('bnc-exact-independent-document-control-links','6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0')
known={r['legacy_length_not_identity']:r['document'] for r in a
       if sum(map(len,r['matched_controls']))==sum(map(len,r['controls_both_sources_nonzero_or_present']))}
assert len(known)==674
a,meta=load('bnc-second-disjoint-document-links')
for r in a:
    k,p=r['legacy_proxy'],r['document']
    assert k not in known and p not in known.values() and r['new_disjoint_controls_agree']>=20 and r['max_nonmatching_legacy_count']<=r['new_disjoint_controls_agree']-10
    known[k]=p
assert len(known)==2908
lookup=json.loads(gzip.decompress((R/'en_lemma_lookup.json.gz').read_bytes()))
c=defaultdict(Counter)
with (R/'bnc-clean2.num').open(encoding='utf-8') as f:
    for s in f:
        w,n,*_=s.strip().split('\t'); k=lookup.get(w,w)
        if k in WORDS:c[k][w]+=int(n)
forbidden=set(meta['new_disjoint_control_words'])
from replay_bnc_document_control_links import ALL
forbidden.update(ALL)
lookup={w.encode():h for h,z in c.items() for w in z}
assert set(z.decode() for z in lookup).isdisjoint(forbidden)
doc_raw=defaultdict(lambda:defaultdict(list))
with lzma.open(R/'bnc-doc.num.xz','rb') as f:
    for i,b in enumerate(f,1):
        w,n,d=b.split()
        if w in lookup and int(d) in known:
            doc_raw[int(d)][w.decode()].append((i,int(n)))
h=re.compile(rb'<w\b[^>]*>\s*(?P<w>'+b'|'.join(sorted(re.escape(w) for w in lookup))+rb')\s*</w>',re.I)
out=defaultdict(list)
with ZipFile(R/'2554.zip') as z:
    for id,rows in doc_raw.items():
        doc=known[id]; b=z.read(doc); literal=Counter(); typed=defaultdict(list)
        for m in h.finditer(b):
            w=m["w"].decode().lower()
            literal[w]+=1
            q={k.decode():v.decode() for k,v in ATTR.findall(m[0].split(b'>',1)[0])}
            head=q.get('hw','').casefold()
            if head!=lookup.get(w.encode()) or q.get('pos')!=WORDS.get(head) or q.get('c5')=='NP0':continue
            typed[w].append(m)
        for w,matches in typed.items():
            r=rows.get(w,[])
            if len(r)!=1 or r[0][1]!=literal[w]:continue
            head=lookup[w.encode()]; l,n=r[0]
            assert len(matches)<=n
            out[head].append([doc,w,l,n,len(matches),[m.start() for m in matches]])
args.out.write_text(json.dumps(out,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
print({w:(len(a),sum(x[4] for x in a)) for w,a in out.items()})

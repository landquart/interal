#!/usr/bin/env python3
"""Read once and reconcile pinned raw corpora with approved normalized spellings."""
import argparse,collections,hashlib,json,re,statistics,unicodedata
from pathlib import Path
from read_public_7z import member_bytes
P={
'uk':('d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4','fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',10938989,2128165157,'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'),
'de':('1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c','0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d',14793403,1627169557,'3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289')}
def sha(b):return hashlib.sha256(b).hexdigest()
def dec(b):
    # Source may contain mixed encodings. Preserve both, using only
    # exact controls to infer whether a candidate mapping reproduces.
    try:return b.decode()
    except UnicodeDecodeError:return b.decode('latin1')
def run(a):
    p=P[a.lang];rows=json.loads(Path(a.approved).read_bytes());approved={k:v for r in rows.values() for k,v in r.items()}
    f=Path(f'sorted.{a.lang}.lemma.unigrams.7z')
    assert sha(f.read_bytes())==p[0] and sha(Path(a.approved).read_bytes())==p[4]
    targets={x.strip() for x in Path(a.targets).read_text().splitlines() if x.strip()}
    keys=set(approved)|targets
    table=collections.defaultdict(lambda:[0,0,0,0])
    observations=collections.defaultdict(list); denominator=0; row=0;rem=b'';h=hashlib.sha256()
    for chunk in member_bytes(f,f'sorted.{a.lang}.lemma.unigrams'):
        h.update(chunk); parts=(rem+chunk).split(b'\n');rem=parts.pop()
        for b in parts:
            count,sep,key=b.removesuffix(b'\r').partition(b'\t')
            assert sep and count.isdigit();n=int(count);row+=1;denominator+=n
            w=dec(key)
            simple=w.lower();casefold=unicodedata.normalize('NFKC',w).casefold(); bare=casefold.strip('.,:;()[]{}"“”!?')
            for k,i in [(simple,0),(casefold,1),(bare,2),(w,3)]:
                if k in keys:table[k][i]+=n
                if k in targets:
                    if not observations[k] or observations[k][-1][0]!=row:observations[k].append((row,w,n))
    assert not rem.strip() and (h.hexdigest(),row,denominator)==p[1:4]
    ratios=[]
    for mode in range(4):
        t=[]
        for w,v in approved.items():
            n=table[w][mode]
            if n>100 and v>0:t.append((round(n*1e6/v),w,n,v))
        if not t:continue
        med=round(statistics.median(x[0] for x in t))
        cnt=collections.Counter(x[0] for x in t)
        controls=[(d,n,sum(abs(table[w][mode]*1e6/d-v)<0.50001e-6 for w,v in approved.items())) for d,n in cnt.most_common(3)]
        ratios.append(dict(mode=mode,median=med,controls=controls,high_usage_controls=t[:20]))
    result=dict(language=a.lang,exact_archive_sha256=p[0],exact_member_sha256=h.hexdigest(),exact_approved_sha256=p[4],
                physical_rows=row,original_total_count=denominator,ratios=ratios,
                scoped=[dict(word=w,observations=observations[w],sums=table[w],approved=approved.get(w)) for w in sorted(targets)],
                no_lexical_allocation=True,absence_is_not_typed_zero=True)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,sort_keys=True)+'\n')
    print(a.lang, row, denominator, [(r['mode'],r['controls']) for r in ratios],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('lang',choices=P);p.add_argument('approved');p.add_argument('targets');p.add_argument('output');run(p.parse_args())

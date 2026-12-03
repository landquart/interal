"""Require the original itWaC unigram and three matching lexical authorities."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip,json
from pathlib import Path
import re,tarfile
from inventory_model_frequency_scopes import digest,dump

ARCHIVE_PIN="b137343dc095e038ebfaef7c743185e85ec35f5322a1b8629b600e6e898c7024"
MORPH_PIN="705da3220c8b7dafa0731f057303da0c474efe248abe6d7ae331d1e470fd55fa"
MODERN_PIN="edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"
NATIVE_PIN="075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"
HEADS={"astensione":"astensione","audizione":"audizione","curiosità":"curiosita","finalità":"finalita","mortalità":"mortalita",
       "negazione":"negazione","validità":"validita"}
CONTROLS={"uditorio","negazionismo","vocale","mortale","finale"}
def scan(path,pin,lines,terms):
    if digest(path)!=pin:raise ValueError("dictionary source version changed")
    rx=re.compile(rb'"word":\s*"('+b"|".join(re.escape(s.encode()) for s in sorted(terms))+rb')"')
    result=defaultdict(list);i=0
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if not rx.search(b):continue
            d=json.loads(b)
            if d.get("lang_code")!="it" or d.get("word") not in terms:continue
            labels=[j for j,s in enumerate(d.get("senses") or [])
                    if s.get("glosses") and not s.get("alt_of") and not s.get("form_of")]
            if labels:result[d["word"]].append([i,d["pos"],labels,sha256(b).hexdigest()])
    if i!=lines:raise ValueError("truncated Italian dictionary")
    return dict(result)

def run(work,morph,modern,native):
    if digest(morph)!=ARCHIVE_PIN:raise ValueError("unrecognized Morph-it package")
    with tarfile.open(morph,"r:gz") as p:
        f=p.extractfile("current_version/morph-it_048.txt")
        if f is None:raise ValueError("missing exact Morph-it record")
        raw=f.read()
    if sha256(raw).hexdigest()!=MORPH_PIN:raise ValueError("different Morph-it lemmatization bytes")
    terms=set(HEADS)|CONTROLS; by=defaultdict(list); invalid=[]
    for n,s in enumerate(raw.decode("latin1").rstrip("\r\n").split("\n"),1):
        parts=s.rstrip("\r").split("\t")
        if len(parts)!=3:
            if any(w in s for w in terms):raise ValueError("invalid targeted Morph-it row")
            invalid.append(n);continue
        word,lemma,pos=parts
        if word in terms or lemma in terms:by[word if word in terms else lemma].append([n,word,lemma,pos])
    if n!=505074:raise ValueError("incomplete Morph-it export")
    with ProcessPoolExecutor(max_workers=2) as p:
        x=p.submit(scan,modern,MODERN_PIN,624122,terms)
        y=p.submit(scan,native,NATIVE_PIN,805088,terms)
        newer,original=x.result(),y.result()
    a=gzip.decompress((work/"wacky-public-source-spelling-evidence.jsonl.gz").read_bytes())
    r=json.loads((work/"wacky-public-source-receipt.json").read_text())
    if sha256(a).hexdigest()!=r["raw_reconciliation_sha256"]:raise ValueError("wrong approved frequency reconstruction")
    labels={d["word"]:d for l in a.splitlines() if (d:=json.loads(l))["language"]=="it" and d["word"] in terms}
    out=[]
    for w in sorted(terms):
        a=labels.get(w) or {};label=a.get("original_spelling_rows") or []
        m=by[w]; g=newer.get(w,[]); h=original.get(w,[])
        same=bool(m and all(x[2]==w and x[3].startswith("NOUN-F:") for x in m))
        one=any(x[1]==w for x in m)
        grammar=all(len(z)==1 and z[0][1]=="noun" for z in (g,h))
        exact=bool(a.get("corpus_wide_numeric_total_reproduced") and len(label)==1 and label[0][1]==w)
        positive=bool(w in HEADS and same and one and grammar and exact)
        out.append(dict(word=w,dictionary=("https://www.treccani.it/vocabolario/"+HEADS[w]+"/") if w in HEADS else None,
            morphit_loci=m,english_edition_dictionary_loci=g,italian_edition_dictionary_loci=h,
            frozen_frequency_source=a.get("approved_source_id"),positive_IPM=a.get("approved_spelling_ipm") if positive else None,
            raw_unigram_loci=label,all_raw_rows_one_case_and_numerically_exact=exact,
            status="unique_noun_lexical_scope_reconciled" if positive else "leave_unallocated",
            excluded_single_sense_allocation=True))
    receipt=dict(official_morphit="https://docs.sslmit.unibo.it/doku.php?id=resources:morph-it",morphit_package_sha256=ARCHIVE_PIN,
        morphit_048_body_sha256=MORPH_PIN,morphit_048_lines=n,malformed_nontarget_morphit_lines=invalid,modern_dictionary_sha256=MODERN_PIN,localized_dictionary_sha256=NATIVE_PIN,
        unique_lexical_scope_count=sum(x["positive_IPM"] is not None for x in out),
        controls_held=sum(x["word"] in CONTROLS and x["positive_IPM"] is None for x in out), production_changed=False,
        attestation_scope="lexical head aggregate, not single senses or independent token-level tagging",
        output_sha256=dump(work/"itwac-unique-lemma-scope-replay.jsonl.gz",out))
    (work/"itwac-unique-lemma-scope-replay-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","morph","modern","native"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.morph,a.modern,a.native)

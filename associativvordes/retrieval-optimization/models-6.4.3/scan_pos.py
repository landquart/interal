from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import file_digest,sha256
from pathlib import Path
from zipfile import ZipFile
from html import unescape
import gzip,json,re
PINS={"xml":"5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5",
      "raw":"5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e",
      "lookup":"8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05"}
WORDS={"parvenu":"SUBST","provenance":"SUBST","revoke":"VERB","effluent":"ADJ","dormitive":"ADJ"}
ATTR=re.compile(rb'([a-zA-Z5]+)="([^"]*)"')
DOC=re.compile(r"download/Texts/[^/]+/[^/]+/[^/]+\.xml\Z")
H=re.compile(rb'<w\b[^>]*\bhw="(?:'+b'|'.join(t.encode() for t in WORDS)+rb')"[^>]*>[^<]*</w>',re.I)

def digest(p):
    with open(p,"rb") as f:return file_digest(f,"sha256").hexdigest()
def run(xml,raw,lookup,controls,out):
    for k,path in {"xml":xml,"raw":raw,"lookup":lookup}.items():
        if digest(path)!=PINS[k]:raise ValueError(f"{k} pin mismatch")
    blob=gzip.decompress(Path(controls).read_bytes())
    if sha256(blob).hexdigest()!="b462b93d597c59081ded60dd8a7c7e19b683b2234fd23acaa795b2b7a6d19c39":
        raise ValueError("control list drift")
    src={r["document"] for r in map(json.loads,blob.splitlines()) if r["fully_matching_word_multiset"]}
    assert len(src)==42
    lut=json.loads(gzip.decompress(Path(lookup).read_bytes()))
    contrib=defaultdict(Counter)
    with open(raw,encoding="utf-8") as f:
        for i,line in enumerate(f,1):
            form,n,*_=line.strip().split("\t");h=lut.get(form,form)
            if h in WORDS:contrib[h][form]+=int(n)
    counts=defaultdict(Counter);approved=defaultdict(Counter); controlled=defaultdict(lambda:defaultdict(Counter))
    with ZipFile(xml) as z:
        docs=sorted(n for n in z.namelist() if DOC.fullmatch(n))
        assert len(docs)==4049 and src<=set(docs)
        for doc in docs:
            rs=z.read(doc)
            for match in H.finditer(rs):
                a,w=match[0].split(b">",1); attrs={k.decode():unescape(v.decode()) for k,v in ATTR.findall(a)}
                h=attrs["hw"].casefold();form=unescape(w[:-4].decode()).strip().casefold();p=attrs.get("pos");c=attrs.get("c5")
                counts[h][p,c,form]+=1
                wanted=p==WORDS[h] and c!="NP0" and form in contrib[h]
                if wanted:approved[h][form]+=1
                if wanted and doc in src: controlled[h][doc][form]+=1
    result={}
    for w in WORDS:
        all_forms=Counter()
        for (p,c,f),n in counts[w].items():all_forms[f]+=n
        result[w]=dict(full_xml_all_pos_counts=[[*k,v] for k,v in sorted(counts[w].items(),key=lambda x:repr(x[0]))],
            matching_documents_target_counts={k:dict(v) for k,v in sorted(controlled[w].items())},
            complete_raw_wordform_contributors=dict(contrib[w]),full_xml_forms_exactly_match_raw=bool(contrib[w] and contrib[w]==all_forms),
            full_xml_typed_positive=dict(approved[w]))
    Path(out).write_text(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+"\n")
    for w,a in result.items():
        print(w,a)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("xml","raw","lookup","controls","out"):p.add_argument("--"+n,required=True)
    run(**vars(p.parse_args()))

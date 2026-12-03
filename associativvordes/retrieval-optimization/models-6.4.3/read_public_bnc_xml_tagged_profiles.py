"""Stream original BNC XML lemma/POS counts and compare them to the locked raw route."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
from zipfile import ZipFile
from html import unescape
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from audit_original_bnc_transformation import DEN,Q,PIN as OLD_PIN

PIN="5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5"
ORIGIN="https://hdl.handle.net/20.500.14106/2554"
ATTR=re.compile(rb'([a-zA-Z5]+)="([^"]*)"')
DOC=re.compile(r"download/Texts/[^/]+/[^/]+/[^/]+\.xml\Z")

def run(work,edition,surface,repo,names=None):
    if (digest(edition),digest(surface))!=(PIN,OLD_PIN):raise ValueError("BNC original source not exact")
    payload=(work/"integrated-reviewed-bindings.jsonl.gz").read_bytes()
    words={x["word"] for x in map(json.loads,gzip.decompress(payload).splitlines())
             if x["language"]=="en" and x["documented_first_component"] and " " not in x["word"]}
    words|={"temporarily","temporary","sanity","sanitary","native","nativity",
        "animation","animator","final","finality","flexible","flexibility","credibility","credible","special"}
    if names is not None:words={x.strip() for x in names.split(",") if x.strip()}
    output="bnc-complete-tagged-lexical-diagnostics" if names is None else "bnc-gcide-priority-tagged-diagnostics"
    norm={x.casefold() for x in words}
    pat=b"|".join(sorted(re.escape(w.encode()) for w in norm))
    check=re.compile(rb'<w\b[^>]*\bhw="(?:'+pat+rb')"[^>]*>(?P<surface>[^<]*)</w>',re.I)
    check_surface=re.compile(rb'<w\b[^>]*>(?P<surface>(?:'+pat+rb')\s*)</w>',re.I)
    tagged=defaultdict(Counter); literal=Counter(); doc_sample=defaultdict(set); idx=0
    with ZipFile(edition) as z:
        files=sorted(n for n in z.namelist() if DOC.fullmatch(n))
        for i,path in enumerate(files,1):
            content=z.read(path)
            for m in check.finditer(content):
                t=m[0]; attrs={k.decode():unescape(v.decode("utf8")) for k,v in ATTR.findall(t.split(b">",1)[0])}
                key=attrs.get("hw","").casefold();tag=attrs.get("pos");c5=attrs.get("c5")
                if key not in norm or tag is None:continue
                uname=unescape(m["surface"].decode("utf8")).strip()
                tagged[key][tag,c5,uname]+=1;doc_sample[key].add(path)
            for m in check_surface.finditer(content):
                key=unescape(m["surface"].decode("utf8")).strip().casefold()
                if key in norm:literal[key]+=1
            if i%500==0:print("BNC XML opened",i,flush=True)
    old={}
    for i,line in enumerate(surface.read_text().splitlines(),1):
        s,*rest=line.split("\t")
        if s in norm and len(rest)==4:old[s]=(i,int(rest[0]))
    approved=repo/"frequency lists/en/bnc-clean2.lemmatized_spacy_ipm6.json"
    freq={w:Decimal(x) for g in json.loads(approved.read_text(),parse_float=Decimal).values() for w,x in g.items() if w in norm}
    out=[];t=Counter()
    for w in sorted(words):
        n=w.casefold();y=tagged[n];ag=Counter()
        for (pos,c5,s),a in y.items():ag[pos]+=a
        sums=sum(ag.values()); v=freq.get(n)
        same=bool(v is not None and sums and (Decimal(sums)*1_000_000/DEN).quantize(Q,rounding=ROUND_HALF_UP)==v)
        same_surface=bool(n in old and old[n][1]==literal[n])
        s=dict(word=w,syntax_labeled_lemma_total=sums,pos_counts=dict(ag),
              selected_wordform_tokens=[[a,b,c,n] for (a,b,c),n in sorted(y.items())],
              literal_surface_count=literal[n],literal_sharoff_count=old.get(n),published_frequency=str(v) if v is not None else None,
              whole_tagged_sum_reconciles_approved_numeric_ipm=same,
              literal_full_BNC_and_sharoff_counts_coincide=same_surface,
              seen_in_BNC_documents=len(doc_sample[n]),lexeme_frequency_automatically_assigned=False,
              no_corpus_text_republished=True)
        t[str(same),str(same_surface)]+=1
        out.append(s)
    r=dict(full_BNC_documents=len(files),publisher_resource=ORIGIN,download_sha256=PIN,selected_heads=len(out),
           numerical_comparisons=[[k,r,n] for (k,r),n in sorted(t.items())],
           original_tagged_record_loci_sha256=dump(work/f"{output}.jsonl.gz",out),
           production_changed=False)
    (work/f"{output}-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","edition","surface","repo"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--names")
    a=p.parse_args();run(a.work,a.edition,a.surface,a.repo,a.names)

"""Seek independently exact BNC document bindings before importing any corpus tags."""
import gzip,json,lzma,re
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,dump
from read_public_bnc_xml_tagged_profiles import DOC,PIN,ATTR
from replay_bnc_original_document_distributions import DOC_PIN

CONTROL_1=tuple("the and of in was were from because could more without there near through after before never always they you".split())
CONTROL_2=tuple("been between these those other which whether when into across against sometimes inside outside above below under almost still although".split())
ALL=CONTROL_1+CONTROL_2
def run(w,edi,old):
    if (digest(edi),digest(old))!=(PIN,DOC_PIN):raise ValueError("wrong exact source versions")
    lbl="bnc-gcide-priority-contributor-replay"
    qs=gzip.decompress((w/(lbl+".jsonl.gz")).read_bytes())
    receipt=json.loads((w/(lbl+"-receipt.json")).read_text())
    if sha256(qs).hexdigest()!=receipt["output_sha256"]:raise ValueError("wrong fixed group")
    target={v[1] for r in map(json.loads,qs.splitlines()) for v in r["original_raw_contributors"]}
    interest={x.encode():x for x in (*ALL,*target)}
    legacy=defaultdict(lambda:defaultdict(list))
    with lzma.open(old,"rb") as f:
        for row,raw in enumerate(f,1):
            word,num,length=raw.split()
            sec=interest.get(word)
            if sec is not None:legacy[sec][int(length)].append((row,int(num)))
    # “the” occurs in all useful old documents. Exclude ambiguous lengths from
    # the start and never treat this proxy as a sufficient document identity.
    lens={l for l,t in legacy["the"].items() if len(t)==1 and l>=1000}
    lens-=set(l for k in ALL for l,t in legacy[k].items() if len(t)>1)
    idx=defaultdict(set)
    for k in ALL:
        for l,t in legacy[k].items():
            if l in lens:idx[k,t[0][1]].add(l)
    plain=re.compile(rb'<w\b[^>]*>\s*(?P<surface>'+b"|".join(sorted(re.escape(x) for x in interest))+rb')\s*</w>',re.I)
    found=defaultdict(list);metrics=Counter()
    with ZipFile(edi) as z:
        paths=sorted(k for k in z.namelist() if DOC.fullmatch(k))
        for i,name in enumerate(paths,1):
            body=z.read(name)
            literal=Counter(); typed=defaultdict(Counter)
            for m in plain.finditer(body):
                word=m["surface"].decode().lower(); literal[word]+=1
                if word in target:
                    attrs={k.decode():v.decode() for k,v in ATTR.findall(m[0].split(b">",1)[0])}
                    typed[word][(attrs.get("hw"),attrs.get("pos"))]+=1
            agree=Counter()
            for k in ALL:
                if literal[k]:
                    for l in idx.get((k,literal[k]),()):agree[l]+=1
            if not agree:metrics["no_document_count_candidates"]+=1;continue
            best,score=agree.most_common(1)[0]
            if score<22 or len([v for v in agree.values() if v>=22])!=1:
                metrics["insufficient_independent_exact_fingerprint"]+=1
                continue
            lists=[[k for k in a if literal[k] and best in idx.get((k,literal[k]),())] for a in (CONTROL_1,CONTROL_2)]
            present=[[k for k in a if literal[k] or best in legacy[k]] for a in (CONTROL_1,CONTROL_2)]
            if min(map(len,lists))<10 or 4*score<3*sum(map(len,present)):
                metrics["fails_disjoint_control_group_or_agreement_rate"]+=1
                continue
            found[best].append(dict(document=name,legacy_length_not_identity=best,matched_controls=lists,
               controls_both_sources_nonzero_or_present=present,raw_has_two_independent_control_matches=True,
               target_strata={k:sorted(([q or "",p or "",c] for (q,p),c in typed[k].items())) for k in sorted(target)
                   if len(legacy[k].get(best,()))==1 and legacy[k][best][0][1]==literal[k] and literal[k]>0},
               no_frequency_transfer=True))
            if i%500==0:print("scanned BNC",i,flush=True)
    records=[]
    for l,items in sorted(found.items()):
        if len(items)==1:records+=items
        else:metrics["multiple_Oxford_XML_documents_matched_same_original_proxy"]+=len(items)
    count=Counter()
    for q in records:
        count.update({word:sum(x[-1] for x in vals) for (word,vals) in q["target_strata"].items()})
    r=dict(checked_Oxford_XML_documents=len(paths),unique_candidate_document_fingerprints=len(records),gates=dict(metrics),
        competing_lengths_not_compared_by_document_length_alone=True,wordform_diagnostic_counts=dict(count),
        no_POS_frequency_assigned=True,production_changed=False,
        output_sha256=dump(w/"bnc-exact-independent-document-control-links.jsonl.gz",records))
    (w/"bnc-exact-independent-document-control-links-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","edition","legacy"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.edition,a.legacy)

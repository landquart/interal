"""Reconcile original token contributions against approved BNC spelling and independent BNC XML.

Never use numeric agreement alone to allocate all counts to a lemma or sense.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
import gzip,json,re
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,dump
from audit_original_bnc_transformation import PIN, DEN, SID
Q=Decimal("0.000001")
def round_ipm(n):
    return (Decimal(n)*1_000_000/DEN).quantize(Q,rounding=ROUND_HALF_UP)
def go(work,raw,approved,wheel,priority=False):
    if digest(raw)!=PIN:raise ValueError("BNС token source changed")
    with ZipFile(wheel) as z:
        material=z.read("spacy_lookups_data/data/en_lemma_lookup.json.gz")
    lemma=json.loads(gzip.decompress(material))
    p={w:Decimal(v) for values in json.loads(approved.read_text(),parse_float=Decimal).values() for w,v in values.items()}
    raw_lines=[];variants={}
    for i,line in enumerate(raw.open(encoding="utf-8"),1):
        f=line.rstrip().split("\t")
        if len(f)==5 and all(x.isdecimal() for x in f[1:]):
            raw_lines.append((i,f[0],int(f[1]),int(f[2])))
    inp="bnc-gcide-priority-tagged-diagnostics" if priority else "bnc-complete-tagged-lexical-diagnostics"
    tag=gzip.decompress((work/(inp+".jsonl.gz")).read_bytes())
    if sha256(tag).hexdigest()!=json.loads((work/(inp+"-receipt.json")).read_text())["original_tagged_record_loci_sha256"]:
        raise ValueError("original tagged file drift")
    exact_strata=list(map(json.loads,tag.splitlines()))
    outbase="bnc-gcide-priority-contributor-replay" if priority else "bnc-original-spacy-contributor-replay"
    rxs=[None,re.compile(r"^[a-z]+$"),re.compile(r"^[a-z]+(?:[-'][a-z]+)*$")]
    candidate_rec={}
    for lookup_rule in (("lookup_case_sensitive",) if priority else ("literal","lookup_case_sensitive","lower_lookup","casefold_lookup")):
        lookup=lambda w:(w if lookup_rule=="literal" else lemma.get(w,w) if lookup_rule=="lookup_case_sensitive"
             else lemma.get(w.lower(),w.lower()) if lookup_rule=="lower_lookup" else lemma.get(w.casefold(),w.casefold()))
        for ni,rx in enumerate(rxs[:1] if priority else rxs):
            for j,field in enumerate((("raw",) if priority else ("raw","adjusted")),2):
                counts=Counter();loc=defaultdict(list)
                for row in raw_lines:
                    i,w=row[:2]
                    if rx and not rx.fullmatch(w):continue
                    lw=lookup(w)
                    counts[lw]+=row[j];loc[lw].append((i,w,row[j]))
                pre=[round_ipm(c)==p[w] for w,c in counts.items() if w in p]
                k=f"{lookup_rule}/{ni}/{field}"
                variants[k]={"reconciled":sum(pre),"compared":len(pre),"total_aggregated":len(counts)}
                if ni==0 and lookup_rule=="lookup_case_sensitive" and field=="raw":
                    candidate_rec=(counts,loc)
    counts,loc=candidate_rec;out=[]
    for r in exact_strata:
        w=r["word"];by_form=Counter()
        for _,_,f,n in r["selected_wordform_tokens"]:by_form[f.casefold()]+=n
        a=Counter()
        for _,f,n in loc.get(w,()):a[f]+=n
        status=("all_forms_reconcile_to_tagged_and_frozen" if a==by_form and p.get(w)==round_ipm(counts[w])
                and len(r["pos_counts"])==1 and by_form else
                "published_total_only_without_identical_contributor_counts" if p.get(w)==round_ipm(counts[w])
                else "published_total_not_reconciled")
        out.append({"word":w,"status":status,"printed_IPM":str(p.get(w)),
                    "original_raw_contributors":loc.get(w,[]),"binned_xml_forms":sorted(by_form.items()),
                    "pos":next(iter(r["pos_counts"])) if len(r["pos_counts"])==1 else None,
                    **(dict(per_literal_original_form_match=bool(p.get(w)==round_ipm(counts[w]) and a==by_form and by_form),
                            archive_lemma_pos_counts=r["pos_counts"], selected_wordform_tokens=r["selected_wordform_tokens"]) if priority else {}),
                    "xml_lexical_frequency_transferred":False,"sense_frequency_asserted":False})
    receipt={"lookup_package_sha256":digest(wheel),"english_lookup_bytes_sha256":sha256(material).hexdigest(),
             "approved_source":SID,"approved_source_sha256":digest(approved),
             "source_surface_rows":len(raw_lines),"experiments":variants,
             "scoped_results":dict(Counter(d["status"] for d in out)),
             "output_sha256":dump(work/f"{outbase}.jsonl.gz",out),
             "new_lexical_allocations":0,"production_changed":False}
    (work/f"{outbase}-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in receipt.items() if k!="experiments"})
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","raw","approved","wheel"):p.add_argument("--"+s,type=Path,required=True)
    p.add_argument("--priority",action="store_true")
    a=p.parse_args();go(a.work,a.raw,a.approved,a.wheel,a.priority)

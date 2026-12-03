"""Reconcile typed original witnesses in one pass per document and drop adjective alternatives."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_DOWN
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import gzip,json,re
from audit_original_bnc_transformation import DEN,SID
from inventory_model_frequency_scopes import digest,dump
from read_public_bnc_xml_tagged_profiles import PIN
from review_frequency_model_frontier import recalc

RAW="bnc-document-ngml-exact-manutenere-recipient-branches-lexical-floors-plus-disjoint-witnesses"
NEW="bnc-document-ngml-manutenere-context-guarded-verbal-frequency"
TAG=re.compile(rb'<w\b([^>]*\bhw="maintain"[^>]*)>\s*([A-Za-z]+)\s*</w>',re.I)
VERB={"VVI","VVN","VVG","VVD","VVB","VVZ"}

def run(w,bnc,repo):
    if digest(bnc)!=PIN:raise ValueError("wrong original Oxford corpus edition")
    d=gzip.decompress((w/(RAW+".jsonl.gz")).read_bytes());r=json.loads((w/(RAW+"-receipt.json")).read_text())
    if sha256(d).hexdigest()!=r["output_sha256"]:raise ValueError("candidate contributor package changed")
    q,=map(json.loads,d.splitlines())
    if q["scope"]!="et11:membership:11768" or q["word"]!="maintain":
        raise ValueError("target words unrelated to grammatical guard")
    by_file=defaultdict(dict);earlier={}
    for f,word,line,alln,n in q["matched_document_and_raw_wordform_loci"]:
        word=word.encode()
        if word in by_file[f]:raise ValueError("duplicate document × wordform")
        by_file[f][word]=n;earlier[f,word]=[f,word.decode(),line,alln]
    good=[]; counts=Counter(); rej=0
    with ZipFile(bnc) as z:
      for f,forms in by_file.items():
        allc=Counter();keep=Counter()
        for m in TAG.finditer(z.read(f)):
            word=m[2].lower()
            if b'pos="VERB"' not in m[1] or word not in forms:continue
            lab=re.search(rb'\bc5="([^"]+)"',m[1])[1].decode()
            both=lab.split("-")
            counts[lab]+=1;allc[word]+=1
            if all(tag in VERB for tag in both):keep[word]+=1
            else:rej+=1
        if allc!=forms:raise ValueError("locked original contributor count cannot be reproduced")
        for word,n in sorted(keep.items()):good.append([*earlier[f,word],n])
    total=sum(v[-1] for v in good)
    if not total or total+rej!=q["number_of_labeled_words_safe_lower"]:
        raise ValueError("missing or duplicated independently recovered witness")
    lo=float((Decimal(total)*1_000_000/DEN).quantize(Decimal(".000001"),rounding=ROUND_DOWN))
    cfg={a["id"]:a for a in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    source=[a|{"ipm":[lo,a["ipm"][1]]} if a["source"]==SID else a for a in q["ipm_by_source"]]
    f,wide=recalc(source,cfg)
    q.update(F=f,weighted_ipm=wide,ipm_by_source=source,
             number_of_labeled_words_safe_lower=total,matched_document_and_raw_wordform_loci=good,
             ambiguous_nonverbal_source_labels_excluded=rej,exact_source_verbal_context_tags=True)
    p=dict(source_locator=RAW,necessary_conflict_count=rej,prior_candidate_tokens=total+rej,retained_exclusive_verb_tokens=total,
        exact_original_source_tag_counts=dict(counts),never_allocates_individual_sense_frequency=True,
        production_changed=False,output_sha256=dump(w/(NEW+".jsonl.gz"),[q]))
    (w/(NEW+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for z in ("work","bnc","repo"):p.add_argument("--"+z,type=Path,required=True)
    a=p.parse_args();run(a.work,a.bnc,a.repo)

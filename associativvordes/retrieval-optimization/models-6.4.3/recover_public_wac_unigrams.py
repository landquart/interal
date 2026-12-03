"""Audit official WaCky unigram releases against their approved Interal derivatives.

These tables contain counts of spellings, no POS. Reconciled raw rows explain
a published aggregate; they never allocate that aggregate to a lexical sense.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from read_public_7z import member_bytes

SOURCE="https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists"
FETCH="https://wacky.sslmit.unibo.it/lib/exe/fetch.php?media=frequency_lists:"
SOURCES={
 "it":("it","3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd","a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138",1559249022,115937,4724603,1909826324),
 "fr":("fr","cf58927cf463ba2f8b67a0f2cf21996c0920e1ef9372e8cf592d3ae096aa1b48","479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4",1290197149,119651,5182078,1613814648),
 "en":("uk","d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4","fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb",None,None,10938989,2128165157),
 "de":("de","1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c","0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d",None,None,14793403,1627169557),
}
Q=Decimal("0.000001")

def norm_ipm(count,denom):
    return (Decimal(count)*1_000_000/Decimal(denom)).quantize(Q,rounding=ROUND_HALF_UP)

def read_totals(path,keys,original):
    filesha=sha256(); rem=b""; sums=defaultdict(int); obs=defaultdict(list); rows=0; total=0
    for chunk in member_bytes(path):
        filesha.update(chunk)
        lines=(rem+chunk).split(b"\n");rem=lines.pop()
        for line in lines:
            rows+=1
            n,sep,w=line.removesuffix(b"\r").partition(b"\t")
            if not sep or not n.isdigit():raise ValueError("malformed unigram")
            sz=int(n);total+=sz
            spelling=w.decode("latin1")
            key=spelling.lower()
            if key in keys:sums[key]+=sz
            if key in original:obs[key].append((rows,spelling,sz))
    if rem.strip():raise ValueError("unexpected source end")
    return rows,total,filesha.hexdigest(),sums,obs

def run(work,archive,repo,raw):
    if digest(archive)!=BASE_LOCK:raise ValueError("raw archive changed")
    profile=defaultdict(set)
    with sql(archive) as d:
        for l,w in d.execute("SELECT language,word FROM spelling_frequency WHERE mode='exact'"):
            if l in SOURCES:profile[l].add(w)
    out=[]; receipt={}
    for l,(k,pin,dataset,den,match_count,lines,total) in SOURCES.items():
        path=raw/(k+".7z")
        local="sorted."+k+".lemma.unigrams.cleaned_recommended_min100_ipm6.json"
        approved_path=repo/"frequency lists"/l/local
        if digest(path)!=pin:raise ValueError("bad public archive source pin")
        approved={w:(i,n) for i,r in json.loads(approved_path.read_text(),parse_float=Decimal,parse_int=Decimal).items() for w,n in r.items()}
        lookup={w.lower() for w in profile[l]}
        a,b,h,sums,observations=read_totals(path,set(approved)|lookup,lookup)
        if (a,b,h)!=(lines,total,dataset):raise ValueError("original corpus snapshot has changed")
        matched=set()
        if den:
            matched={w for w,(_,x) in approved.items() if norm_ipm(sums[w],den)==x}
            if len(matched)!=match_count:raise ValueError(f"reconciliation changed in {l}: {len(matched)}")
        # The English/German assets are archived for audit but no cleaning
        # arithmetic/encoding is asserted for them. No suspect locator published.
        if den:
            for w in sorted(profile[l]):
                key=w.lower();orig=observations[key];r,ipm=approved.get(key,(None,None))
                condition=("absent_cleaned_row_no_approved_ipm" if r is None else
                    "raw_latin1_lowercase_rows_reproduce_approved_total" if key in matched else
                    "raw_rows_do_not_reproduce_approved_total")
                out.append(dict(language=l,word=w,approved_source_id=l+"/"+local,normalized_original_key=key,
                  approved_spelling_rank=r,approved_spelling_ipm=str(ipm) if ipm is not None else None,
                  corpus_wide_numeric_total_reproduced=key in matched,source_tagged_by_pos=False,
                  original_spelling_rows=orig,original_case_preserved_frequency_count=sum(n for _,s,n in orig if s==w),
                  source_status=condition,lexeme_ipm_certified=False,sense_ipm_certified=False))
        receipt[l]={"original_asset":FETCH+"sorted."+k+".lemma.unigrams.7z","original_asset_sha256":pin,
           "original_body_sha256":h,"original_rows":a,"original_total_count":b,"approved_source":l+"/"+local,
           "approved_sha256":digest(approved_path),"approved_spelling_rows":len(approved),
           "approved_denominator_reconstructed":den,"spelling_aggregates_reconciled":len(matched) if den else None,
           "spelling_aggregates_not_reconciled":len(approved)-len(matched) if den else None,
           "raw_source_bindable_to_cleaned_version":den is not None,"lexeme_allocation":False}
    p=dict(sources=receipt,public_release_page=SOURCE,scoped_spelling_observations=len(out),
            approved_frequency_changes=0,production_changed=False,
            raw_reconciliation_sha256=dump(work/"wacky-public-source-spelling-evidence.jsonl.gz",out))
    (work/"wacky-public-source-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p,flush=True)

if __name__=="__main__":
    arg=ArgumentParser(description=__doc__)
    for x in ("work","archive","repo","raw"):arg.add_argument("--"+x,type=Path,required=True)
    a=arg.parse_args();run(a.work,a.archive,a.repo,a.raw)

"""Quantify POS ambiguity in itWaC without reallocating transformed frequency rows."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv,gzip,io,json
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from inventory_model_frequency_scopes import digest,dump

REF="4b4b59762e5e4480af1f8e9a4f4131c9201cea47"
PROJECT=f"https://github.com/franfranz/Word_Frequency_Lists_ITA/tree/{REF}"
VIEW_COUNT=1909826282
ARTIFACTS={
 "noun":("itwac_nouns_lemmas_raw_2_0_0.zip","3afce2ae33468ee0e5730f12af9ce23c7c89bd02c67e881a6c463e149f697f1f"),
 "adj":("itwac_adj_lemmas_raw_2_1_0.zip","6b0db6d41fb3d841096cd15d918de1b76dfb7481ceca0685ec4b2e405c7dcdc5"),
}
def read(path,target,p):
    rows=defaultdict(list);forms=defaultdict(set);count=0
    with ZipFile(path) as z:
        member,=z.namelist()
        with z.open(member) as f:
            for line,a in enumerate(csv.DictReader(io.TextIOWrapper(f,encoding="latin1",newline="")),2):
                count+=1
                if a["POS"]!=p:raise ValueError("type column unexpectedly mixed")
                word,form,n=a["lemma"],a["Form"],int(a["Freq"])
                forms[form].add(word)
                if word in target:rows[word].append((line,form,n))
    return rows,forms,count

def run(work,directory):
    evidence=gzip.decompress((work/"wacky-public-source-spelling-evidence.jsonl.gz").read_bytes())
    lock=json.loads((work/"wacky-public-source-receipt.json").read_text())
    if sha256(evidence).hexdigest()!=lock["raw_reconciliation_sha256"]:raise ValueError("original source trace mismatch")
    approved={r["word"]:r for r in map(json.loads,evidence.splitlines()) if r["language"]=="it"}
    scopes=gzip.decompress((work/"certified-classical-first-formations.jsonl.gz").read_bytes())
    cert=json.loads((work/"certified-classical-first-formations-receipt.json").read_text())
    if sha256(scopes).hexdigest()!=cert["output_sha256"]:raise ValueError("classical overlay changed")
    targets={x["word"] for x in map(json.loads,scopes.splitlines()) if x["language"]=="it"}|{"finale","finalità","finalista","finalizzare","finalizzazione"}
    by=defaultdict(list); char={}
    for p,(file,h) in ARTIFACTS.items():
        path=directory/file
        if digest(path)!=h:raise ValueError("typed view pin mismatch")
        rows,forms,count=read(path,targets,"NOUN" if p=="noun" else "ADJ")
        char[p]={"rows":count,"original_file_sha256":h,
                 "multiple_lemma_keys_after_token_totals_join":sum(len(v)>1 for v in forms.values())}
        for w in sorted(targets):
            rs=rows[w]
            confirmed=[a for a in rs if len(forms[a[1]])==1]
            uncertain=[a for a in rs if len(forms[a[1]])!=1]
            ar=approved.get(w);lex=ar["approved_spelling_ipm"] if ar else None
            by[w].append(dict(pos=p,typed_rows=rs,split_lemma_form_rows=uncertain,
                  corpus_typed_form_count_excluding_ambiguous_surface_forms=sum(n for _,_,n in confirmed),
                  not_an_ipm_allocation_for_approved_source=True,resolves_a_single_sense=False))
    results=[dict(word=w,official_spelling_frequency=approved.get(w),outside_source_positive_POS_research=rs) for w,rs in sorted(by.items())]
    r=dict(original_tagged_source=PROJECT,independent_publisher_denominator=VIEW_COUNT,
      official_download_denominator=lock["sources"]["it"]["original_total_count"],
      reviewed_terms=len(by),replays=char,approved_lexeme_allocations_granted=0,
      reason="Different processing stage; grouping by surface form and merging onto lemma can duplicate counts. Keep raw POS totals as independent evidence, not replacements for approved IPM.",
      outcome_sha256=dump(work/"itwac-typed-research-only.jsonl.gz",results),production_changed=False)
    (work/"itwac-typed-view-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
    for row in results:
        if row["word"] not in {"finale","finalità"}:continue
        print(row["word"],[(t["pos"],t["corpus_typed_form_count_excluding_ambiguous_surface_forms"])
                         for t in row["outside_source_positive_POS_research"]],flush=True)
if __name__=="__main__":
    a=ArgumentParser(description=__doc__)
    for x in ("work","directory"):a.add_argument("--"+x,type=Path,required=True)
    q=a.parse_args();run(q.work,q.directory)

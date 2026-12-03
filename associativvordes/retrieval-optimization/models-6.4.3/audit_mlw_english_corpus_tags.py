"""Verify that every new English original contributor has unambiguous adjective tags."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from read_public_bnc_xml_tagged_profiles import PIN
from audit_remaining_earliest_source_paths import locked

def run(w,bnc):
    if digest(bnc)!=PIN:raise ValueError("unapproved original XML corpus")
    slug="bnc-document-mlw-exact-medieval-recipient-branches-lexical-floors-plus-disjoint-witnesses"
    rows=gzip.decompress((w/(slug+".jsonl.gz")).read_bytes())
    if sha256(rows).hexdigest()!=json.loads((w/(slug+"-receipt.json")).read_text())["output_sha256"]:
        raise ValueError("candidate evidentiary packet drift")
    exact=locked(w,"mlw-exact-medieval-recipient-branches.jsonl.gz","mlw-exact-medieval-recipient-branches-receipt.json","output_sha256")
    out=[]
    with ZipFile(bnc) as z:
        for q in map(json.loads,rows.splitlines()):
            if (exact[q["scope"]]["word"],exact[q["scope"]]["language"],exact[q["scope"]]["exact_archive_POS"])!=(q["word"],"en","adj"):
                raise ValueError("unexpected lexical scope")
            c=Counter();unique=set()
            for f,word,_,_,n in q["matched_document_and_raw_wordform_loci"]:
                if (f,word) in unique:raise ValueError("duplicate contributor line")
                unique.add((f,word));d=z.read(f);seen=0
                pattern=rb'<w\b[^>]*\bhw="'+re.escape(q["word"].encode())+rb'"[^>]*>\s*'+re.escape(word.encode())+rb'\s*</w>'
                for m in re.finditer(pattern,d,re.I):
                    tag=re.search(rb'\bc5="([^"]+)"',m[0]); c[tag[1].decode() if tag else "?"]+=1;seen+=1
                if seen!=n:raise ValueError("exact source-word count or part of speech changed")
            if c!={"AJ0":q["number_of_labeled_words_safe_lower"]}:raise ValueError("an ambiguous or incorrect source tag needs manual lexical review")
            out.append(dict(scope=q["scope"],word=q["word"],independent_unambiguous_adjective_tags=c["AJ0"],original_corpus_context_not_redistributed=True,
                 no_sense_counts_assigned=True,production_changed=False))
    n="stage643-mlw-english-unambiguous-source-tags"
    p=dict(exact_scopes_confirmed=len(out),explicit_unambiguous_adjective_contributors=sum(r["independent_unambiguous_adjective_tags"] for r in out),
      source_edition_sha256=PIN,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","bnc"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.bnc)

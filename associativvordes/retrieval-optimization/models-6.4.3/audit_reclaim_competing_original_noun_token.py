"""Prevent the typed BNC witness of a different noun from migrating to falconry reclaim."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import gzip,json,re
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from read_public_bnc_xml_tagged_profiles import PIN as BNC_PIN
from verify_anglo_norman_falconry_reclaim_scope import SCOPE

SLUG="bnc-document-anglo-norman-falconry-exact-branches-lexical-floors-plus-disjoint-witnesses"
def run(w,bnc):
    if digest(bnc)!=BNC_PIN:raise ValueError("wrong original corpus edition")
    data=gzip.decompress((w/(SLUG+".jsonl.gz")).read_bytes())
    r=json.loads((w/(SLUG+"-receipt.json")).read_text())
    if sha256(data).hexdigest()!=r["output_sha256"]:raise ValueError("frequency witness receipt does not match candidate bytes")
    row,=map(json.loads,data.splitlines())
    if row["scope"]!=SCOPE or row["number_of_labeled_words_safe_lower"]!=1:
        raise ValueError("expected exactly one tagged original contributor to review")
    (loc,raw,key,alln,n),=row["matched_document_and_raw_wordform_loci"]
    if (raw,alln,n)!=("reclaim",1,1):raise ValueError("wrong word or unreviewed tagged witness")
    with ZipFile(bnc) as z:
        chunk=z.read(loc)
    span,=re.finditer(rb'<w\b[^>]*>\s*reclaim\s*</w>',chunk,re.I)
    txt=re.sub(rb"<[^>]+>",b"",chunk[span.start()-155:span.end()+30])
    if b'c5="NN1-VVB"' not in span[0] or not re.search(rb"baggage\s+reclaim",txt,re.I):
        raise ValueError("the one contextual lexical identity adjudication is no longer reproducible")
    out=[dict(scope=SCOPE,candidate_original_contributor_document=loc,candidate_original_contributor_lineno=key,
              original_byte_hash=sha256(chunk).hexdigest(),emitted_corpus_PoS="SUBST",source_tag="NN1-VVB",
              lower_frequency_witness_refuted_for_exact_scope=True,corpus_context_has_distinct_modern_airport_use=True,
              historical_falconry_lexical_F_after_context_gate=None,missing_amount_not_zero=True,
              first_documented_derivational_model_retained=True,shared_corpus_context_text_not_published=True,production_changed=False)]
    n="stage643-anglo-norman-reclaim-conflicting-original-noun-witness"
    receipt=dict(validated_tagged_witnesses=1,refuted_lexical_witnesses=1,retained_historical_model=True,
          current_exact_F_allocations=0,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for z in ("work","bnc"):p.add_argument("--"+z,type=Path,required=True)
    a=p.parse_args();run(a.work,a.bnc)

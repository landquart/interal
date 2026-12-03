"""Compare all non-markup counts against the publisher’s per-document BNC ledger."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from html import unescape
import gzip,json,lzma,re,string
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,dump
from replay_bnc_original_document_distributions import DOC_PIN
from read_public_bnc_xml_tagged_profiles import PIN

CONNECT=rb"<(?:w|c)\b[^>]*>([^<]*)</(?:w|c)>"
SPLIT=re.compile(r'''([,./<>?!"%&^*()'])''')
PUNCT=set(string.punctuation)
# The older exported corpus retained entity names and a document wrapper as
# tokens; none is a target. Published raw lexical rows are left unchanged.
MARKUP={b"apos",b"amp",b"doc",b"quot"}
def tokens(xml):
    result=[]
    for m in re.finditer(CONNECT,xml):
        form=unescape(m[1].decode("utf8")).replace("\u00a0"," ")
        for t in SPLIT.sub(r" \1 ",form).split():
            if t[0] not in PUNCT and t[-1] not in PUNCT and not t.isnumeric():
                k=t.lower().encode("utf8")
                if k not in MARKUP:result.append(k)
    return Counter(result)

def run(w,edition,old):
    if (digest(edition),digest(old))!=(PIN,DOC_PIN):raise ValueError("source identity drift")
    b=gzip.decompress((w/"bnc-exact-independent-document-control-links.jsonl.gz").read_bytes())
    rec=json.loads((w/"bnc-exact-independent-document-control-links-receipt.json").read_text())
    if sha256(b).hexdigest()!=rec["output_sha256"]:raise ValueError("broken document fingerprint base")
    selected={q["legacy_length_not_identity"]:q for q in map(json.loads,b.splitlines()) if
        sum(map(len,q["matched_controls"]))==sum(map(len,q["controls_both_sources_nonzero_or_present"]))}
    pending={}; checks=defaultdict(Counter); results=[]
    with ZipFile(edition) as z:
        for n,x in sorted(selected.items()):
            pending[n]=tokens(z.read(x["document"]))
    with lzma.open(old,"rb") as f:
        for row,b in enumerate(f,1):
            word,n,l=b.rstrip().split()
            l=int(l)
            if l not in pending:continue
            if word in MARKUP:
                checks[l]["retained_legacy_markup_rows"]+=1;continue
            old_n=pending[l].pop(word,None)
            checks[l]["predecessor_scope_old_source_rows"]+=1
            if old_n==int(n):
                checks[l]["same_full_count"]+=1
            else:
                checks[l]["old_source_discrepancy"]+=1
    for name,q in sorted(selected.items()):
        c=checks[name]; mism=c["old_source_discrepancy"]+len(pending[name])
        if not c["same_full_count"]:raise ValueError("no verified source presence")
        results.append(dict(document=q["document"],compared_original_word_rows=c["predecessor_scope_old_source_rows"],
             exact_word_rows=c["same_full_count"],nonmatching_old_source_word_rows=c["old_source_discrepancy"],
             legacy_markup_rows_held_separate=c["retained_legacy_markup_rows"],
             word_rows_only_open_XML=len(pending[name]),fully_matching_word_multiset=mism==0,
             positive_target_grammar_counts=q["target_strata"] if mism==0 else {},
             model_or_sense_not_assigned=True))
    out=dict(all_present_fingerprints_matched=len(results),complete_multiset_matches=sum(x["fully_matching_word_multiset"] for x in results),
        identical_lexical_document_scope_has_priority_over_size_only_match=True,word_tokenization_rule="public-lower punctuation filter and all lexical word counts outside an explicit four-word legacy metadata quarantine",
        quarantined_literal_words=sorted(k.decode() for k in MARKUP),
        output_sha256=dump(w/"bnc-all-lexical-word-identical-document-controls.jsonl.gz",results),
        no_frequency_assignment_in_diagnostic=True,production_changed=False)
    (w/"bnc-all-lexical-word-identical-document-controls-receipt.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print(out,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","edition","legacy"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.edition,a.legacy)

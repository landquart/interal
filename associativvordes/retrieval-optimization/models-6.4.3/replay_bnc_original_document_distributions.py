"""Replay original BNC occurrence counts from the publisher's per-document ledger.

Document length is not a document ID. No POS is inferred from otherwise identical
lengths, and rows excluded by an author's document-count cutoff are not zero.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json,lzma
from pathlib import Path
from audit_original_bnc_transformation import PIN as SPELLING_PIN
from inventory_model_frequency_scopes import dump,digest

DOC_PIN="c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040"
DOC_ORIGIN="https://github.com/ssharoff/robust/blob/0c167487798b804c9128f4bf35558ea8fc1772df/bnc-doc.num.xz"
def run(work,doc,raw):
    if (digest(doc),digest(raw))!=(DOC_PIN,SPELLING_PIN):raise ValueError("BNC original source changed")
    bridge=gzip.decompress((work/"bnc-original-spacy-contributor-replay.jsonl.gz").read_bytes())
    pin=json.loads((work/"bnc-original-spacy-contributor-replay-receipt.json").read_text())
    if sha256(bridge).hexdigest()!=pin["output_sha256"]:raise ValueError("altered approved contributor evidence")
    qs={s for r in map(json.loads,bridge.splitlines()) for _,s,_ in r["original_raw_contributors"]}
    target_bytes={x.encode() for x in qs}; q={}; public={}; target=defaultdict(list); agg=defaultdict(lambda:[0,0]); n=0
    with lzma.open(doc,"rb") as f:
        for n,b in enumerate(f,1):
            try:w,a,k=b.split();a=int(a);k=int(k)
            except ValueError:raise ValueError("misparsed original document row "+str(n))
            if not 0<a<=k:raise ValueError("invalid document contribution")
            h=agg[w];h[0]+=a;h[1]+=1
            if w in target_bytes:target[w].append((n,a,k))
    counts=Counter(); anomalies=[]
    for i,line in enumerate(raw.open(encoding="utf8"),1):
        p=line.rstrip("\r\n").split("\t")
        if len(p)!=5:raise ValueError("misparsed original word row")
        w,c1,_,_,d=p
        a,n_docs=agg.get(w.encode(),(0,0));ok=(a,n_docs)==(int(c1),int(d))
        counts["word_rows_both_columns_equal" if ok else "word_rows_not_equal"]+=1
        if not ok and len(anomalies)<20:anomalies.append((i,w,int(c1),int(d),a,n_docs))
        public[w.encode()]=int(d)
        if w in qs:q[w]=dict(word=w,original_word_row=i,counts_reproduced=ok,
               indexed_original_components=target[w.encode()],original_word_count=int(c1),original_document_count=int(d),
               all_document_rows_carry_granular_pos=False,document_identity_from_length=False)
    finished=[q[w] for w in sorted(q)]
    # This threshold is verified on every raw spelling, not assumed from a README example.
    min_public_docs=min(public.values())
    retained_by_observed_threshold={w for w,v in agg.items() if v[1]>=min_public_docs}
    omitted=sorted(retained_by_observed_threshold-public.keys())
    score=gzip.decompress((work/"bnc-original-surface-diagnostics.jsonl.gz").read_bytes())
    scopepin=json.loads((work/"bnc-original-surface-receipt.json").read_text())
    if sha256(score).hexdigest()!=scopepin["scope_sha256"]:raise ValueError("changed target scope list")
    extra=[];conditions=Counter()
    for o in map(json.loads,score.splitlines()):
        w=o["word"]; wb=w.encode("utf8")
        cnt=agg.get(wb)
        if cnt is not None:
            st=("literal_row_already_in_published_raw_wordlist" if wb in public else
                "literal_row_omitted_below_document_cutoff" if cnt[1]<min_public_docs else
                "absent_from_published_raw_despite_document_coverage")
        else:st="exact_wordform_absent_from_preserved_document_ledger_not_a_lemma_zero"
        conditions[st]+=1
        if wb not in public:
            extra.append(dict(word=w,diagnostic=st,original_observed_wordform_count=cnt[0] if cnt else None,
                 original_observed_document_count=cnt[1] if cnt else None,
                 approved_lexeme_ipm=None,zero_lexeme_ipm_inferred=False))

    r=dict(original_document_ledger=DOC_ORIGIN,archive_sha256=DOC_PIN,source_document_distributions=n,
           source_word_rows=len(agg),target_document_ledger_words=len(finished),fully_reconciled_target_words=sum(r["counts_reproduced"] for r in finished),
           exact_document_identity_reconciled=False,production_changed=False,anomalies=anomalies,**counts,
           observed_minimum_document_count=min_public_docs,raw_words_meeting_observed_document_count=len(retained_by_observed_threshold),
           above_cutoff_not_in_public_wordlist=len(omitted),above_cutoff_missing_examples=[w.decode() for w in omitted[:15]],
           archived_wordform_conditions=dict(conditions),archived_wordform_coverage_sha256=dump(work/"bnc-original-document-coverage.jsonl.gz",extra),
           output_sha256=dump(work/"bnc-original-document-distributions.jsonl.gz",finished))
    (work/"bnc-original-document-distributions-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in r.items() if k!="anomalies"},flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","doc","raw"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    # Establish the target vocabulary from the locked rows in run, not any corpus text.
    run(a.work,a.doc,a.raw)

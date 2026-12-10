"""Audit captured isolated-word spaCy mapping; never allocate a lexical numerator."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import file_digest
import json
from pathlib import Path
import spacy

EXPECTED = {
    "original_intermediate": "f50463023d1105ae3db30e6c20d95a762ab0d38812353b3a36582bd79c40075c",
    "approved": "2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f",
    "exact_frontier": "8394d677a1c0582b17ce7c7c9879d220802763e9224393239697dcb846314370",
}
MUST_VERSION="3.8.11"
MODEL="3.8.0"

def sha(path):
    with open(path,"rb") as f:
        return file_digest(f,"sha256").hexdigest()

def run(intermediate, approved, frontier, result):
    inputs = dict(original_intermediate=intermediate, approved=approved, exact_frontier=frontier)
    if {k:sha(p) for k,p in inputs.items()} != EXPECTED:
        raise ValueError("Locked inputs changed")
    if spacy.__version__ != MUST_VERSION:
        raise ValueError("Unexpected spaCy runtime")
    nlp=spacy.load("en_core_web_sm",disable=["parser","ner"])
    if nlp.meta.get("version")!=MODEL:
        raise ValueError("Unexpected historical model")
    raw=json.loads(Path(intermediate).read_bytes(),parse_float=Decimal)
    active=json.loads(Path(frontier).read_bytes())["active_profile_totals"]
    terms={w.strip().lower() for _,w,*_ in active}
    words=[(int(i), form.strip(), value) for i,x in raw.items() for form,value in x.items()]
    if len(words)!=105936:
        raise ValueError("Unexpected approved contributor inventory")
    totals=defaultdict(float)
    inputs_by_head=defaultdict(list)
    by_literal={}
    for (i,word,v),doc in zip(words,nlp.pipe((s for _,s,_ in words),batch_size=1000),strict=True):
        head=doc[0].lemma_.lower().strip() if len(doc) else word.lower().strip()
        if head:
            totals[head]+=float(v)
            inputs_by_head[head].append((i,word,str(v)))
        if word in terms:
            by_literal[word]=(i,head,str(v))
    rebuilt={str(rank):{word:round(value,6)} for rank,(word,value) in
             enumerate(sorted(totals.items(),key=lambda z:(-z[1],z[0])),1)}
    if (json.dumps(rebuilt,ensure_ascii=False,indent=2)+"\n").encode() != Path(approved).read_bytes():
        raise ValueError("Historical replay failed byte parity")
    frozen={w:(i,x) for i,a in rebuilt.items() for w,x in a.items()}
    keys=sorted({d[1] for d in by_literal.values() if d[1]})
    now={}
    for w in sorted(terms):
        hit=by_literal.get(w)
        frozen_head=frozen.get(w)
        if frozen_head is not None:
            label="intact_head_exists_review_V181_gate"
        elif hit and hit[1]:
            label="literal_contributor_redirected_by_isolated_producer"
        elif hit:
            label="literal_removed_by_empty_lemma"
        else:
            label="literal_absent_from_original_cleaned_inventory"
        now[w]=dict(status=label,literal_rank_mapped_head_ipm=hit,approved_literal_head=frozen_head)
    out={"schema":"stage643-bnc-missing-upper-contributor-frontier/1","sha256_inputs":EXPECTED,
         "source":"https://ssharoff.github.io/frqc/#english","spacy":MUST_VERSION,"model":MODEL,
         "frozen_output_verified_byte_identical":True,"profile_ids":[[r[0],r[1]] for r in active],
         "word_status_counts":dict(Counter(d["status"] for d in now.values())),
         "profiles":now,"inverse_groups":{k:{"output_rank_ipm":frozen[k],
            "inputs_rank_form_printed_ipm":inputs_by_head[k]} for k in keys},
         "guard":"Counts are frozen spelling contributors, not token context. No source, lexeme, or rank writes. No union/cap until exact POS/sense identity and full eligible spelling preimage proof."}
    Path(result).write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("intermediate","approved","frontier","output"):
        p.add_argument(a)
    a=p.parse_args()
    run(a.intermediate,a.approved,a.frontier,a.output)

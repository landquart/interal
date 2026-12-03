"""Reattach exact localized source readings to independently attested Latin pivots."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import latin,read_classical,traverse,LS_URL
from certify_classical_first_formations import normalize_rule,RULES,candidates

HEAD=re.compile(r"[A-Za-zÀ-ɏ]+(?:[\u0300-\u036f][A-Za-zÀ-ɏ]*)*")
RU=re.compile(r"\b(?:от|из|через|к)\s+(?:позднелат\.|среднелат\.|лат\.)\s+([A-Za-zÀ-ɏ]+)",re.I)
DE=re.compile(r"\b(?:lateinisch(?:e[nmrs]?)?|mittellateinisch(?:e[nmrs]?)?)\s+([A-Za-zÀ-ɏ]+)",re.I)
AMBIGUITY=re.compile(r"\b(?:или из|или от|возможно,? из|возможно,? от|либо из|unklar|umstritten|vielleicht aus|oder aus|möglicherweise aus)\b",re.I)

def native_head(edition,data):
    tx=data if isinstance(data,list) else [data]
    if not tx or any(AMBIGUITY.search(s) for s in tx if isinstance(s,str)):return None
    regex=RU if edition=="ru" else DE
    lemma=[]
    for w in tx:
        if not isinstance(w,str):continue
        m=regex.search(w)
        if m and HEAD.fullmatch(m[1]):lemma.append(latin(m[1]))
    if len(set(lemma))==1:return lemma[0]
    return None

def run(work,lewis):
    local=json.loads((work/"localized-model-reading-audit-receipt.json").read_text())
    trace=gzip.decompress((work/"rebound-localized-exact-archives.jsonl.gz").read_bytes())
    if sha256(trace).hexdigest()!=local["localized_scope_sha256"]:raise ValueError("local link hash mismatch")
    heads=read_classical(lewis);rules={normalize_rule(k):v for k,v in RULES.items()}
    controls=[];out=[];t=Counter()
    for a in map(json.loads,trace.splitlines()):
        i=a["scope"];all_options=[]
        for ev in a["observations"]:
            if ev["status"]!="exact_gloss_and_original_reference":continue
            p,=ev["proof"];donor=native_head(ev["edition"],p["etymology_text"])
            if not donor:continue
            chain,stop=traverse(heads,donor)
            all_options.append((p,donor,chain,stop))
        reason="no_unambiguous_explicit_classical_source_in_localized_reading"
        allowed=[]
        for p,donor,chain,stop in all_options:
            if len(chain)<2:continue
            detected=candidates({"archive_id":i,"status":"independent_directed_classical_chain_on_exact_native_scope",
                            "family":a["family"],"classical_chain":chain},rules)
            if len(detected)==1:allowed.append((p,donor,detected[0]))
        if all_options and not allowed:reason="explicit_localized_donor_no_reviewed_first_pivot"
        elif allowed:
            components={(q["component"],latin(q["historical_child"])) for p,d,q in allowed}
            competing={donor for _,donor,_,_ in all_options}-{donor for _,donor,_ in allowed}
            if len(components)!=1 or competing:reason="competing_localized_pivots_stay_open"
            else:
                reason="localized_exact_lexical_scope_with_independent_reviewed_classical_pivot"
                p,d,q=allowed[0]
                f=a["family"].split(":")[-1];l=a["language"];key=latin(q["historical_child"])
                out.append(dict(archive_id=i,family=a["family"],language=l,word=a["word"],lexeme=a["lexeme"],sense=a["sense"],
                     first_component=q["component"],stable_model=f"stage643:model:{f}:{l}:latin-pivot:{key}",
                     localized_original_locus=[p["edition"],p["archive_sha256"],p["line"],p["slot"],p["record_sha256"]],
                     historical_pivot=q,reference=LS_URL,model_pool_closed=False,representative=None))
        t[reason]+=1; controls.append(dict(scope=i,word=a["word"],reason=reason))
    receipt=dict(scopes_checked=len(controls),scope_outcomes=dict(t),documented_first_component_scopes=len(out),
             per_language=dict(Counter(x["language"] for x in out)),production_changed=False,final_representatives=0,
             output_sha256=dump(work/"localized-classical-first-formations.jsonl.gz",out))
    (work/"localized-classical-first-formations-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

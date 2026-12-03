"""Validate early historical formations on exact cited Romance-edition scope anchors."""
from argparse import ArgumentParser
from collections import Counter
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import read_classical,traverse,latin,LS_URL
from certify_classical_first_formations import RULES,normalize_rule,candidates

LAT={
 "fr":re.compile(r"\b(?:du|au)\s+(?:bas\s+|latin\s+médiéval\s+)?latin\s+([A-Za-zÀ-ɏ]+)",re.I),
 "it":re.compile(r"\b(?:dal|del)\s+latino(?:\s+tardo)?\s+([A-Za-zÀ-ɏ]+)",re.I),
 "es":re.compile(r"\bdel\s+latín(?:\s+tardío)?\s+([A-Za-zÀ-ɏ]+)",re.I)
}
ALT=re.compile(r"\b(?:ou du latin|ou bien|d.o[r]?igine incertaine|peut-être du latin|o del latín|quiz[aá]s del latín|posiblemente del latín|oppure dal latino|forse dal latino)\b",re.I)

def donor(e):
    txt=e["etymology_text"] if isinstance(e["etymology_text"],list) else [e["etymology_text"]]
    txt=[s for s in txt if isinstance(s,str)]
    if any(ALT.search(q) for q in txt):return None
    words=[]
    for q in txt:
        m=LAT[e["edition"]].search(q)
        if m:words.append(latin(m[1]))
    if len(set(words))==1:return words[0]
    return None

def run(work,lewis):
    r=json.loads((work/"romance-cited-reading-receipt.json").read_text())
    z=gzip.decompress((work/"romance-cited-reading-evidence.jsonl.gz").read_bytes())
    if sha256(z).hexdigest()!=r["detailed_scopes_sha256"]:raise ValueError("localized locus witness changed")
    heads=read_classical(lewis);norm={normalize_rule(k):v for k,v in RULES.items()}
    t=Counter();out=[]
    for a in map(json.loads,z.splitlines()):
        i=a["scope"];found=[];possibilities=set()
        for x in a["readings"]:
            v=donor(x)
            if not v:continue
            possibilities.add(v)
            branch,reason=traverse(heads,v)
            rules=candidates({"archive_id":i,"status":"independent_directed_classical_chain_on_exact_native_scope",
                   "family":a["family"],"classical_chain":branch},norm)
            if len(rules)==1:found.append((x,v,rules[0]))
        if not possibilities:state="no_unambiguous_old_romance_latin_donor"
        elif not found:state="old_romance_latin_donor_without_reviewed_first_formation"
        elif ({v for _,v,_ in found}!=possibilities or
              len({(q["component"],latin(q["historical_child"])) for _,_,q in found})!=1):
            state="different_possible_documentary_pivots"
        else:
            state="additional_exact_doc_first_component"
            x,v,q=found[0];f=a["family"].split(":")[-1];l=a["language"]
            out.append(dict(archive_id=i,family=a["family"],language=l,word=a["word"],lexeme=a["lexeme"],sense=a["sense"],
               first_component=q["component"],stable_model=f"stage643:model:{f}:{l}:latin-pivot:{latin(q['historical_child'])}",
               localized_original_locus=[x["edition"],x["pin"],x["source_line"],x["slot"],x["raw_sha256"]],
               historical_pivot=q,reference=LS_URL,model_pool_closed=False,representative=None))
        t[state]+=1
    rec=dict(source_scope_count=sum(t.values()),per_stage_status=dict(t),new_scope_proofs=len(out),
           source_sha256=r["detailed_scopes_sha256"],output_sha256=dump(work/"romance-classical-first-formations.jsonl.gz",out),
           changed_memberships=0,production_changed=False)
    (work/"romance-classical-first-formations-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

"""Reopen graph-only candidates by exact language-title using prior pinned article databases."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256,file_digest
import gzip
import json
from pathlib import Path
import sqlite3
from intake_stage642 import dump

PIN={
 "wiki-de.sqlite":"e6cc10f5b91b8048d85851ae8010c8df3e8efaa4366302164bd4cfbc3621ad57",
 "wiki-ru.sqlite":"5748a65ca398abd3f09c2c0dd84767b17e9288c44b26b58e5a32aaa41fc80645",
 "vasmer.sqlite":"dfce03b88a8cd9ed5f12eb29a150fa486251c851032c15c34d0d7285fa7955ee",
}
def load(path,digest):
    raw=gzip.decompress(path.read_bytes())
    if sha256(raw).hexdigest()!=digest:raise ValueError(f"{path.name} checksum mismatch")
    return list(map(json.loads,raw.splitlines()))

def run(work, sources):
    root=work
    proof=json.loads((root/"additional-evidence-triage-receipt.json").read_text())
    graph=[r for r in load(root/"additional-evidence-triage.jsonl.gz",proof["output_uncompressed_sha256"])
           if r["study_disposition"]=="graph_only_until_article_binding"]
    pending=json.loads((root/"archive-removal-reasons-receipt.json").read_text())
    bound=[r for r in load(root/"archive-removal-reasons-108.jsonl.gz",pending["output_uncompressed_sha256"])
            if r["stage11"]["class"]=="provisional_form_screen"]
    keys={(r["language"],r["word"]) for r in graph+bound}
    if len(graph)!=12059 or len(bound)!=76:raise ValueError("unexpected source-reopening scope")
    found=defaultdict(list);counts=Counter()
    for name,pin in PIN.items():
        path=sources/name
        with path.open("rb") as f:actual=file_digest(f,"sha256").hexdigest()
        if actual!=pin:raise ValueError(f"unrecognized {name}")
        with sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
            if name.startswith("wiki"):
                all_rows=db.execute("SELECT language,word,line,pos,raw_sha256,sense_slots FROM article ORDER BY line")
                for lang,word,line,pos,raw_pin,n in all_rows:
                    if (lang,word) not in keys:continue
                    a=db.execute("SELECT payload FROM article WHERE line=?",(line,)).fetchone()[0]
                    item=json.loads(a)
                    slots=[{"slot":i,"glosses":json.loads(gl)} for i,gl in db.execute("SELECT slot,glosses FROM reading WHERE line=? ORDER BY slot",(line,))]
                    if len(slots)!=n:raise ValueError(f"incorrect article slots {name}:{line}")
                    if not (sha256(a).hexdigest()==raw_pin or sha256(a.rstrip(b"\r\n")).hexdigest()==raw_pin or sha256(a+b"\n").hexdigest()==raw_pin):
                        raise ValueError(f"retained article hash lost {name}:{line}")
                    found[lang,word].append({"edition":name,"archive_sha256":pin,"line":line,"pos":pos,"raw_sha256":raw_pin,
                              "senses":slots,"etymology_field_available":bool(item.get("etymology_text") or item.get("etymology_texts") or item.get("etymology_templates"))})
                    counts[name]+=1
            else:
                for word,line,doc in db.execute("SELECT word,number,payload FROM article ORDER BY number"):
                    if ("ru",word) not in keys:continue
                    p=json.loads(doc)
                    found["ru",word].append({"edition":name,"archive_sha256":pin,"line":line,"raw_sha256":sha256(doc.encode()).hexdigest(),
                    "historical_dictionary_page":p.get("pages"),"etymology_field_available":bool(p.get("origin") or p.get("general"))})
                    counts[name]+=1
    verdict=Counter(); out=[]
    for r in graph+bound:
        articles=found[r["language"],r["word"]]
        lane="archived_form_screen" if "archive_label" in r else "additional_graph_pair"
        significance=("title_and_etymology_content_reopened_requires_bound_path" if any(x["etymology_field_available"] for x in articles) else
                      "exact_title_no_etymology_content" if articles else "no_exact_title_in_retained_article_sources")
        verdict[lane,significance]+=1
        out.append({"scope":r,"retained_titles":articles,"gate":significance,"no_membership_inferred":True})
    rep={"status":"three_pinned_article_sources_reopened_no_automatic_acceptance","graph_worklist":len(graph),"form_screen_worklist":len(bound),
      "exact_articles_by_source":dict(counts),"outcomes":[[a,b,n] for (a,b),n in sorted(verdict.items())],
      "uncompressed_sha256":dump(root/"graph-and-form-screen-source-bindings.jsonl.gz",out),"production_changed":False}
    (root/"graph-and-form-screen-source-receipt.json").write_text(json.dumps(rep,sort_keys=True,indent=2)+"\n")
    print(rep)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","sources"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.sources)

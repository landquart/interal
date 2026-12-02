"""Cross-check historical supplementary citations without promoting source link mentions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from intake_stage642 import dump

COMPETING=re.compile(r"(?:\b(?:oder|vielleicht|wahrscheinlich|possibly|or|perhaps)\b|(?:или|возможно|вероятно|неясн|предполож|сравни))",re.I)

def content_attrs(w):
    for p in (w.get("source"),w.get("terminal",{}).get("source"),
              w.get("anchor",{}).get("source"),
              *[g.get("witness",{}).get("source") for g in w.get("historical_path",[])]):
        if isinstance(p,dict) and p.get("line") and (p.get("sha256") or p.get("raw_sha256")):
            yield p["edition"],p["line"],p.get("raw_sha256") or p["sha256"]

def run(work):
    path=work/"catalogue64"
    all_rows=[]
    counters=Counter()
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        d.execute("attach database ? as carriers",((path/"full-carriers.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",))
        for q,l,w,h,raw in d.execute("SELECT query,language,word,witness_sha,payload FROM search_evidence WHERE layer='supplementary_routes'"):
            if sha256(raw.encode()).hexdigest()!=h:raise ValueError("source layer changed")
            for p in json.loads(raw)["witnesses"]:
                mode=p["mode"]
                if mode=="glemm_explicit_definition":continue
                wit=p["witness"]; citations=[]
                for ed,i,digest in content_attrs(wit):
                    result=d.execute("SELECT language,word,pos,raw_sha256,sense_count FROM carriers.article WHERE edition=? AND line=?",(ed,i)).fetchone()
                    exact = list(result[:3])+[result[-1]] if result and result[-2]==digest else None
                    citations.append({"edition":ed,"line":i,"raw_sha256":digest,"same_byte_archive_article":exact})
                prose=[wit.get("etymology_text","")]
                prose.extend(g.get("witness",{}).get("etymology_text","") for g in wit.get("historical_path",[]))
                if any(COMPETING.search(t) for t in prose if isinstance(t,str)):
                    state="comparative_or_alternative_prose_not_a_unique_direction"
                elif mode in ("labelled_historical_origin","labelled_modern_origin"):
                    state="link_label_needs_exact_direction_and_component"
                elif mode=="historical_variety":
                    state="historical_variety_identity_not_established"
                else:
                    state="typed_historical_route_requires_terminal_exact_sense_and_boundary"
                n=sum(bool(c["same_byte_archive_article"]) for c in citations)
                counters[l,mode,state]+=1
                all_rows.append({"query":q,"language":l,"word":w,"parent_witness_sha256":h,"mode":mode,"state":state,
                    "citations":citations,"exact_cached_source_article_count":n,"membership_outcome":"insufficient_evidence",
                    "published_membership_changed":False})
    report={"historical_witnesses":len(all_rows),"historical_pairs":len({(r["query"],r["language"],r["word"]) for r in all_rows}),
        "at_least_one_exact_archive_article":sum(bool(r["exact_cached_source_article_count"]) for r in all_rows),
        "by_language_mode_state":[[l,m,s,n] for (l,m,s),n in sorted(counters.items())],
        "sha256":dump(work/"supplementary-historical-scopes.jsonl.gz",all_rows),"production_changed":False}
    (work/"supplementary-historical-scopes-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

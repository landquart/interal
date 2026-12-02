"""Retrieve pinned archive-sense and exact dual-source reading pairs."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from collect_selected_current_forms import collect
from intake_stage642 import dump

def run(work,editions):
    raw=gzip.decompress((work/"glemm-independent-article-readings.jsonl.gz").read_bytes())
    pin=json.loads((work/"glemm-independent-article-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["sha256"]:raise ValueError("wrong cross-reference")
    selections={}
    source_locs=defaultdict(dict)
    for r in map(json.loads,raw.splitlines()):
        if not r["second_source_status"].startswith("independent_articles"):continue
        a,=[o for o in r["independent_source_options"] if len(o["archive_exact_options"])==1 and len(o["target_slots"])==1
             and len(o["base_lexical_options"])==1 and len(o["base_lexical_options"][0][2])==1]
        q,l,w=(r[k] for k in ("query","language","word")); base_line,base_pin,base_slots=a["base_lexical_options"][0]
        stable=[(base_line,base_pin),(a["target_line"],a["target_sha256"])]
        u=selections.setdefault((q,l,w),{"locator":a,"glemm":[],"sources":stable,"query":q,"language":l,"word":w})
        if u["locator"]!=a:raise ValueError("a second source must not replace the earlier scope")
        u["glemm"].append(r["source"])
        for n,h in stable:
            if source_locs[l].setdefault(n,h)!=h:raise ValueError("source article disagreement")
    data={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={l:pool.submit(collect,editions/f"{l}.gz",requests) for l,requests in source_locs.items()}
        data={l:f.result() for l,f in jobs.items()}
    results=[]
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for (q,l,w),s in selections.items():
            u,a,lex,sense=s["locator"]["archive_exact_options"][0]
            (document,)=d.execute("SELECT document_json from archive_evidence where id=?",(a,)).fetchone()
            source,target=[data[l][n] for n,_ in s["sources"]]
            archiv=json.loads(document)
            s.update({"archive_scope":{"id":a,"registry_id":u,"lexeme_id":lex,"sense_id":sense,"sense":archiv["sense"],"source_refs":archiv["sources"]},
                     "exact_base_source":source,"exact_terminal_source":target})
            print(l,w,archiv["sense"], " | ",source["reading_slots"]," | ",target["reading_slots"])
            results.append(s)
    if len(results)!=pin["unique_queries_ready"]:raise ValueError("lost finite case")
    h=dump(work/"finite-glemm-reading-context-19.jsonl.gz",results)
    (work/"finite-glemm-reading-context-receipt.json").write_text(json.dumps({"records":len(results),"sha256":h},sort_keys=True)+"\n")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions)

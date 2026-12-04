"""One exact Latin sweep and evidence-only routing for the short development queue."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from reopen_classical_model_chains import E,H,LS_PIN,latin,stated_parents
from prioritize_stage643_complete_source_bundles import current_bundle

BLOCKERS="b038a8210787c0ae0be61aae8bd3717580937956a7722fd06a355e010e1af577"
PLAN="7fd911f22541da0ad8498f1d5e2b513353435a3a30b92afe187dd9cde125e365"

def sweep(raw, targets):
    heads={t:[] for t in targets}
    for node in E.finditer(raw):
        m=H.search(node[0])
        if m is None:continue
        spelling=unescape(m[1].decode("utf-8"))
        key=latin(spelling)
        if key not in heads:continue
        intro=re.split(rb"<sense\b",node[0],maxsplit=1)[0]
        notes=re.findall(rb"<etym(?:\s[^>]*)?>(.*?)</etym>",intro,re.S)
        note=unescape(re.sub("<[^>]+>","",notes[0].decode("utf-8")).strip()) if len(notes)==1 else ""
        heads[key].append(dict(entry=node[1].decode(),documentary_head=spelling,entry_sha256=sha256(node[0]).hexdigest(),
                               introductory_etymology=note,stated_parent_keys=list(stated_parents(note))))
    return heads

def run(work, groups, source, out):
    raw=gzip.decompress(groups.read_bytes())
    if sha256(raw).hexdigest()!=BLOCKERS:raise ValueError("working scope set changed")
    g=list(map(json.loads,raw.splitlines()))
    plan,meta=current_bundle(work,g)
    j=lines(plan)
    if sha256(j).hexdigest()!=PLAN:raise ValueError("historical worklist changed")
    eligible=[r for r in plan if len(r["ranked_source_lookups"])==1 and r["retrieval_hypotheses_not_formations"] and r["requires_independent_review_for_each_scope"]]
    if len(eligible)!=187:raise ValueError("short route count changed")
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=LS_PIN:raise ValueError("dictionary edition changed")
    needles={latin(r["ranked_source_lookups"][0]["lookup"][1]) for r in eligible if r["ranked_source_lookups"][0]["lookup"][0]=="la"}
    match=sweep(raw,needles)
    rows=[]
    for r in eligible:
        q,=r["ranked_source_lookups"]
        la,term=q["lookup"]
        heads=match[latin(term)] if la=="la" else []
        k="not_latin_source" if la!="la" else "no_exact_head" if not heads else "unique_documentary_head" if len(heads)==1 else "multiple_documentary_heads"
        rows.append(dict(family=r["family"],language=r["language"],archival_model=r["archived_group"],
            scopes=q["recipient_scopes"],route=[la,term],lookup_status=k,heads=heads,
            classification_inferred=False))
    raw=lines(rows)
    out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-short-latin-evidence.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    c=Counter(x["lookup_status"] for x in rows)
    receipt=dict(source_sha256=LS_PIN,development_blockers_sha256=BLOCKERS,route_plan_sha256=PLAN,
        output_sha256=sha256(raw).hexdigest(),routes=dict(c),unique_latin_targets=len(needles),
        exact_latin_targets=sum(bool(m) for m in match.values()),exact_latin_nodes=sum(map(len,match.values())),
        scopes_with_located_latin_article=len({s for r in rows if r["heads"] for s in r["scopes"]}),
        membership_changed=False,model_changed=False,frequency_changed=False,protected_scores_accessed=False)
    (out/"stage643-short-latin-evidence-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)

def lines(rows):
    return "".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in rows).encode("utf-8")

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("work","groups","source","out"):p.add_argument("--"+key,type=Path,required=True)
    run(**vars(p.parse_args()))

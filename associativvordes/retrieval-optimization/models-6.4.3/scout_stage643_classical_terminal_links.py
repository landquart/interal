"""One pinned Latin pass for terminal cross-references; never assign recipient models."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json
import re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

OUT="stage643-classical-terminal-link-leads"
GRAPH="stage643-shared-formation-graph"
PAT=re.compile(rb'\bv\. ([a-z]+) (?:<sense[^>]*>)?<hi rend="ital">fin\.</hi>')

def key(raw):
    return latin(raw).replace("-","")

def links(raw,rows):
    index=defaultdict(list)
    for m in E.finditer(raw):
        head=H.search(m[0])
        if head:
            index[key(head[1].decode())].append((m[1].decode(),m[0]))
    out=[]; native_keys=set()
    for b in rows:
        h=b["historical_lookup"]
        if h["language"]!="la":
            continue
        fold=key(h["heading"])
        native_keys.add(fold)
        child=index[fold]
        if len(child)!=1:
            continue
        cid,body=child[0]
        if len(body)>1100:
            # Do not mistake a later sense's comparison for the entry's sole instruction.
            continue
        matches=PAT.findall(body)
        if len(matches)!=1:
            continue
        parent=index[matches[0].decode()]
        if len(parent)!=1 or parent[0][0]==cid:
            continue
        pid,pbody=parent[0]
        headings=[key(raw.decode()) for raw in H.findall(pbody)]
        if len(headings)<2 or headings[1:].count(fold)!=1:
            continue
        out.append(dict(receiver_historical_lookup=h,source=[LS_URL,cid,sha256(body).hexdigest(),
                    pid,sha256(pbody).hexdigest()],matching_child_orthographic_heads=1,
                    recipient_scopes=[r["scope"] for r in b["eligible_recipients"]],
                    conditional_whole_groups=b["conditional_whole_groups"],historical_role_only_requires_recipient_validation=True))
    return out, len(native_keys)


def run(w,source):
    if digest(source)!=LS_PIN:
        raise ValueError("unapproved Latin edition")
    rec=json.loads((w/(GRAPH+"-receipt.json")).read_text())
    payload=gzip.decompress((w/(GRAPH+".jsonl.gz")).read_bytes())
    if sha256(payload).hexdigest()!=rec["private_graph_sha256"] or rec["protected_validation_labels_accessed"]:
        raise ValueError("unapproved or protected graph input")
    out,n=links(source.read_bytes(),map(json.loads,payload.splitlines()))
    result=dict(distinct_folded_latin_queries=n,redirect_routes=len(out),
                distinct_recipient_scopes=len({i for r in out for i in r["recipient_scopes"]}),
                conditional_unique_groups=len({g for r in out for g in r["conditional_whole_groups"]}),
                automatic_model_or_membership_decisions=0,production_changed=False,
                output_sha256=dump(w/(OUT+".jsonl.gz"),out))
    (w/(OUT+"-receipt.json")).write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result)

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.source)

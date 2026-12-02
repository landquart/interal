"""One explicit native→historical→historical-anchor path; candidate-only trial."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import time

from explicit_prose_routes import NATIVE_PINS, links, POS_MAP, load_frame, encode
from raw_replay.replay import hk, load, groups, walk, STRONG
from retrieval import check_pin, digest, open_snapshot, proposal_present
from etymdb_fullform import historical_bridges
from lewis_short_fullform import historical_bridges as lewis_short_bridges


def compare(sources, historical, parser, external=None):
    roots=defaultdict(list, external or {}); first=[];counts=Counter()
    for edition,path in sources:
        pin,n=NATIVE_PINS[edition]; check_pin(path,pin)
        with gzip.open(path,"rb") as f:
            for i,raw in enumerate(f,1):
                row=json.loads(raw)
                lang,word=row.get("lang_code"),row.get("word")
                if not word:continue
                head=hk(lang,word)
                if head and external is None:
                    for j,t in enumerate(row.get("etymology_templates",())):
                        for how,g in groups(t,lang,parser):
                            if how!="explicit":continue
                            for arc in walk(g):
                                if len(arc)!=1 or arc[0]["relation"] not in STRONG:continue
                                tail=hk(arc[0]["language"],arc[0]["term"])
                                if tail==head or tail not in historical:continue
                                for q in sorted({s["query"] for s in historical[tail]}):
                                    roots[head].append({"query":q,"edition":edition,"line":i,"pin":pin,
                                                        "raw_sha256":sha256(raw).hexdigest(),
                                                        "template_slot":j,"historical_word":list(head),
                                                        "anchor":list(tail),"relation":arc[0]["relation"]})
                elif lang==edition and row.get("etymology_links"):
                    pos=POS_MAP.get(row.get("pos"))
                    if not pos:continue
                    for method,k,w in links(edition,word,parser.article_text(row),row["etymology_links"]):
                        if method=="historical_direct":
                            first.append((k,{"word":word,"language":lang,"pos":pos,"edition":edition,"line":i,
                                             "pin":pin,"raw_sha256":sha256(raw).hexdigest(),**w}))
        if i!=n:raise ValueError("source line census changed")
        counts[edition]=i
    result={}
    for head,modern in first:
        for donor in roots.get(head,()):
            q=donor["query"]
            result.setdefault((q,modern["language"],modern["word"],modern["pos"]),
                              {"status":"candidate_only","query":q,"modern":modern,"historical":donor})
    return result,roots,counts,len(first)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("de","ru","inputs","out"):
        p.add_argument("--"+n,type=Path,required=True)
    sources=p.add_mutually_exclusive_group()
    sources.add_argument("--etymdb",type=Path)
    sources.add_argument("--lewis-short",type=Path)
    a=p.parse_args()
    began=time.monotonic();parser,anchors,_=load()
    etym_rows=None
    external=None
    if a.etymdb:
        external,etym_rows=historical_bridges(a.etymdb,anchors)
        print(f"EtymDB historical IDs: {etym_rows}; guarded historical heads: {len(external)}",flush=True)
    lewis_rows=None
    if a.lewis_short:
        external,lewis_rows=lewis_short_bridges(a.lewis_short,anchors)
        (a.out).mkdir(parents=True,exist_ok=True)
        (a.out/"guarded-historical-roots.json").write_text(json.dumps(list(external.values()),ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    pairs,roots,counts,n=compare([("de",a.de),("ru",a.ru)],anchors,parser,external)
    frame=load_frame(Path(__file__).parent/"reconciled-800.jsonl.gz")
    previous=json.loads((Path(__file__).parent/"explicit-prose-results"/"receipt.json").read_text())
    covered={h["id"] for h in previous["hits"]}
    pending={(r["family"].replace(":family:",":element:"),r["language"],r["word"]):r
        for r in frame if not r["spelling_candidate_after_derivatives"] and r["id"] not in covered}
    hits={};wrong=set();known_excluded=set()
    with open_snapshot(a.inputs) as db:
        exclusions=set(db.execute("""SELECT d.family_id,e.language,e.word FROM owner_decision d
            JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'""").fetchall())
        b={(q,l,w) for q,l,w,p in pairs}
        new=sum(not proposal_present(db,k) for k in b)
        for k,r in sorted(pairs.items()):
            q,lang,word,pos=k
            m=pending.get(k[:3])
            if (q.replace(":element:",":family:",1),lang,word) in exclusions:
                known_excluded.add(k[:3]);continue
            if m is None or m["archive_status"] in {"later_exclusion","frequency_only_hold"}:continue
            if pos!=POS_MAP.get(m["pos"]):wrong.add(m["id"]);continue
            hits[m["id"]]=r
    a.out.mkdir(parents=True,exist_ok=True)
    out=a.out/"candidate-routes.jsonl"
    out.write_text("".join(encode(r)+"\n" for _,r in sorted(pairs.items())),encoding="utf-8")
    receipt={"historical_source":"EtymDB" if a.etymdb else "Lewis & Short" if a.lewis_short else "native_wiktionary",
             "etymdb_historical_ids":etym_rows,
             **({"lewis_short_entries":lewis_rows} if a.lewis_short else {}),"source_lines":dict(counts),"native_explicit_donor_occurrences":n,"typed_historical_heads_to_anchor":len(roots),
             "candidate_pairs":len(b),"pairs_outside_four_fixed_layers":new,"known_excluded_spelling_overlaps":len(known_excluded),
             "wrong_pos_remaining_overlaps":len(wrong),"new_development_hits":len(hits),"hits":hits,
             "candidate_sha256":digest(out),"runtime_seconds":round(time.monotonic()-began,3),
             "canonical_memberships_added":0,"independent_test_used":False,"production_changed":False}
    (a.out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in receipt.items() if k!="hits"},ensure_ascii=False))
if __name__=="__main__":
    main()

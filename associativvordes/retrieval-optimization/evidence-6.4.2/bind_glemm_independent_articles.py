"""Cross-check forward GLeMM definition evidence against exact same-language articles."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from intake_stage642 import dump
from reopen_six_edition_heads import collect

LOCAL={"af","affix","compound","prefix","suffix","back-form"}
POS={"N":"noun","V":"verb","A":"adj","R":"adv","ADV":"adv","ADJ":"adj"}

def run(work,editions,diag):
    sys.path.insert(0,str(diag))
    from typed_paths import operands
    doc=gzip.decompress((work/"glemm-definition-route-replay.jsonl.gz").read_bytes())
    proof=json.loads((work/"glemm-definition-route-receipt.json").read_text())
    if sha256(doc).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("morphology witness source drift")
    bylang=json.loads((work/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    pins={l:h for l,u,_,h in [line.split("\t") for line in (editions/"sources.tsv").read_text().splitlines()]}
    rows=[r for r in map(json.loads,doc.splitlines()) if r["status"] in {
         "explicit_definition_needs_exact_archived_anchor","exact_prior_anchor_and_literal_definition_needs_independent_article"}]
    wanted=defaultdict(set)
    for r in rows:
        l,w=r["language"],r["word"]
        source=r["source"]; anchor=source["anchor"]
        bw=anchor.get("term",source["fields"][0])
        wanted[l].update((w,bw,bw.lower(),bw[:1].upper()+bw[1:]))
    print("REQUESTS",len(rows),{l:len(v) for l,v in wanted.items()},flush=True)
    arts=defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures={l:pool.submit(collect,l,editions/f"{l}.gz",pins[l],bylang[l]["source_lines"],words) for l,words in wanted.items()}
        for l,f in futures.items():
            n,res=f.result()
            for r in res:arts[l,r["word"]].append(r)
            print("REOPENED",l,len(res),flush=True)
    def independent(a):
        return [s for s in a["reading_slots"] if s["glosses"] and not s["form_of"] and not s["alt_of"]]
    evidence=[]; counts=Counter()
    with sqlite3.connect((work/"experimental-evidence.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as d:
        for x in rows:
            q,l,w=x["query"],x["language"],x["word"];f=q.replace(":element:",":family:",1)
            source=x["source"]; a=source["anchor"]; fields=source["fields"]
            title=a.get("term",fields[0]); targets=arts[l,w]
            choices=[]
            for art in targets:
                if POS.get(fields[3])!=art["pos"]:continue
                for i,t in enumerate(art["etymology_templates"]):
                    for typ,lang,spelling in operands(t,l,True):
                        if typ not in LOCAL or lang!=l or not spelling or spelling.lower()!=title.lower():continue
                        prefix,= [spelling]
                        b=[b for b in arts[l,prefix] if b["pos"]==POS.get(fields[1]) and independent(b)]
                        history=[(id,arch,lex,sense) for id,arch,lex,sense in d.execute("""
                           SELECT x.development_id,x.archive_id,x.lexeme,x.sense FROM development_archive_crosswalk x
                           JOIN archive_evidence a ON a.id=x.archive_id
                           WHERE x.family=? AND x.language=? AND x.word=? AND lower(a.pos)=?
                           AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
                           AND a.archive_status='confirmed'""",(f,l,prefix,POS.get(fields[1])))]
                        if a.get("source_record_id"):
                            history=[h for h in history if h[1]==a["source_record_id"]]
                        k={"source_title":prefix,"relation":typ,"template_slot":i,"target_sha256":art["raw_sha256"],
                           "target_line":art["line"],"target_slots":[s["slot"] for s in independent(art)],
                           "base_lexical_options":[[u["line"],u["raw_sha256"],[s["slot"] for s in independent(u)]] for u in b],
                           "archive_exact_options":history}
                        choices.append(k)
            best=[o for o in choices if len(o["archive_exact_options"])==1 and len(o["target_slots"])==1
                  and len(o["base_lexical_options"])==1 and len(o["base_lexical_options"][0][2])==1]
            if len(best)==1:status="independent_articles_and_prior_scope_ready_for_exact_boundary_review"
            elif not targets:status="no_exact_target_heading_in_pinned_edition"
            elif not choices:status="exact_heading_without_independent_explicit_same_language_base"
            else:status="independent_prose_reopens_heading_but_identity_is_not_unique"
            counts[l,status]+=1
            evidence.append({**x,"second_source_status":status,"independent_source_options":choices,"proof_alone_grants_no_membership":True})
    report={"claims_reopened":len(rows),"by_language_and_status":[[l,s,n] for (l,s),n in sorted(counts.items())],
       "unique_queries_ready":len({(r["query"],r["language"],r["word"]) for r in evidence if r["second_source_status"].startswith("independent_articles")}),
       "sha256":dump(work/"glemm-independent-article-readings.jsonl.gz",evidence),"production_changed":False}
    (work/"glemm-independent-article-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","editions","diagnostic"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.editions,a.diagnostic)

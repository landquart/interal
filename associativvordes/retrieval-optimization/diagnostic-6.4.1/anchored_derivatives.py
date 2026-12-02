"""One explicit same-language base edge from a prior confirmed development scope.
The original 800 gaps are held out of the seeds; the output is candidate-only.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
import unicodedata

from reconcile_archives import match_fields, stage02_records
from retrieval import check_pin, digest, open_snapshot
from exact_archive import scope
from raw_replay.replay import js, load, write

ROOT=Path(__file__).parent
DERIVED={"der","der+","derived","back-form","backformation"}
SAFE_ROLES={"suffix":(2,), "prefix":(3,)}
LANGUAGE=re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
TITLE=re.compile(r"[^][{}<>|#:;\x00-\x1f]+")
POS_MAP={"adj":"adj","adv":"adv","noun":"noun","verb":"verb","name":"name","num":"num",
    "adjective":"adj","adverb":"adv","proper noun":"name"}

def stem_key(l,w):
    if not isinstance(w,str) or not w or w.strip()!=w or w.startswith(("-","*")) or w.endswith("-") or not TITLE.fullmatch(w):
        return None
    return l,unicodedata.normalize("NFC",w)

def base_links(templates,lang):
    for slot,t in enumerate(templates):
        a=t.get("args")
        if not isinstance(a,dict) or a.get("1")!=lang:continue
        rel=t.get("name")
        if rel in DERIVED:
            if rel in ("back-form","backformation"):
                donor,word=a.get("lang1",lang),a.get("2")
            else:
                donor,word=a.get("2"),a.get("3")
            if donor==lang and stem_key(donor,word):
                yield "explicit_same_language_derivation",slot,word,t
        elif rel in SAFE_ROLES:
            for i in SAFE_ROLES[rel]:
                word=a.get(str(i)); donor=a.get(f"lang{i-1}",lang)
                if donor==lang and stem_key(donor,word):
                    yield "explicit_affix_base",slot,word,t
        elif rel=="ety" and a.get("2") in (":der",":der+",":derived") and not a.get("4"):
            operand=a.get("3","")
            if not isinstance(operand,str):continue
            donor,_,word=operand.partition(":")
            if donor==lang and stem_key(donor,word):
                yield "explicit_same_language_derivation",slot,word,t

def seeds(db,approved,held):
    aliases={q:json.loads(x) if x else [] for q,x in db.execute(
        "SELECT id,json_extract(payload,'$.previous_labels') FROM query_metadata")}
    revoked={(f,l,w,x,s) for f,l,w,x,s in db.execute("""
        SELECT d.family_id,e.language,e.word,e.lexeme_id,e.sense_id FROM owner_decision d
        JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'
    """)}
    pools=defaultdict(list)
    for id_,f,l,w,lx,s,raw in db.execute("""SELECT id,family,language,word,lexeme_id,sense_id,payload
         FROM archival_diagnostic WHERE split='development' ORDER BY id"""):
        if id_ in held or (f,l,w,lx,s) in revoked or not f or f[:12]!="et11:family:":continue
        k=stem_key(l,w); q=f.replace(":family:",":element:",1)
        if not k or q not in aliases:continue
        p=json.loads(raw);source_id=p.get("locator",{}).get("source_record_id")
        if source_id not in approved:continue
        r,n=approved[source_id]
        scope_={"family":f,"language":l,"word":w,"pos":r["pos"],"gloss":p.get("gloss")}
        errors,_=match_fields(scope_,r,source_id,aliases[q],allow_editorial=True)
        if errors:continue
        if not r["pos"]:continue
        pools[k].append({"query":q,"family":f,"archive_membership_id":id_,"lexeme_id":lx,"sense_id":s,
            "source_pos":r["pos"],"source_record_id":source_id,"approved_table_line":n})
    return pools

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("inputs","accepted","kaikki-dir","previous","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    check_pin(a.previous,"5c9f18f1bbbf5b67d62be1cfa6c58b53118006a221128a6c9fd4b051be8b64ab")
    all_previous={r["id"]:r for r in map(json.loads,a.previous.open(encoding="utf-8"))}
    if len(all_previous)!=800:raise ValueError("Missing original gap frame")
    approved,table_pin=stage02_records(a.accepted)
    with open_snapshot(a.inputs) as db:
        pool=seeds(db,approved,set(all_previous))
    if not pool:raise ValueError("No verifiable source-backed seeds")
    editions=json.loads((ROOT/"edition-ledger/receipt.json").read_text())["languages"]
    source_rows=[]
    for l,e in sorted(editions.items()):
        file=a.kaikki_dir/(l+".gz");expected=e["source"]["sha256"];out=a.out/(l+"-routes.jsonl")
        check_pin(file,expected)
        cp=a.out/(l+"-checkpoint.json")
        pins={"source_sha256":expected,"approved_table_sha256":table_pin,
              "code_sha256":digest(Path(__file__))}
        if cp.exists() and out.exists():
            rec=json.loads(cp.read_text())
            if rec["pins"]==pins and digest(out)==rec["output_sha256"]:
                source_rows.append(rec);continue
        t=time.monotonic();counts=Counter()
        def scan():
            with gzip.open(file,"rb") as stream:
                for i,raw in enumerate(stream,1):
                    counts["lines"]+=1
                    ar=json.loads(raw)
                    if ar.get("lang_code")!=l:raise ValueError("Unexpected language")
                    target=ar.get("word")
                    if not stem_key(l,target):continue
                    for typ,slot,parent,template in base_links(ar.get("etymology_templates",()),l):
                        if parent==target:continue
                        for seed in pool.get(stem_key(l,parent),()):
                            counts[typ]+=1
                            yield {"query":seed["query"],"language":l,"word":target,"status":"candidate_only",
                              "source":{"edition":"enwiktionary-"+l,"sha256":expected,"line":i,
                               "raw_sha256":hashlib.sha256(raw).hexdigest(),"template_slot":slot,
                               "template":template,"pos":ar.get("pos"),"glosses":[s.get("glosses",[]) for s in ar.get("senses",())]},
                              "seed":seed,"relation":typ,"base":parent}
        write(out,scan())
        if counts["lines"]!=e["census"]:raise ValueError("Wrong pinned census")
        rec={"language":l,"pins":pins,"counts":dict(counts),"output_sha256":digest(out),"seconds":round(time.monotonic()-t,3)}
        cp.write_text(js(rec)+"\n")
        source_rows.append(rec);print(l,counts,flush=True)
    pairs=defaultdict(set);matched=defaultdict(list)
    wanted={(r["query"],r["language"],r["word"]):r for r in all_previous.values()}
    for file in sorted(a.out.glob("*-routes.jsonl")):
        for r in map(json.loads,file.open(encoding="utf-8")):
            k=(r["query"],r["language"],r["word"]);pairs[r["relation"]].add(k)
            if k in wanted:matched[k].append(r)
    metrics={}
    for mode,s in pairs.items():
        w=[wanted[k] for k in s if k in wanted]
        valid=[x for x in w if not(x["owner_excluded"] or x["prior_spelling_hit"])]
        metrics[mode]={"distinct_pairs":len(s),"gap_hits":len(w),
           "known_exclusions_hit":sum(x["owner_excluded"] for x in w),
           "new_nonexcluded_spelling_hits":len(valid),
           "new_same_pos_spelling_hits":sum(any(r["source"]["pos"]==x["pos"] and r["relation"]==mode
              for r in matched[(x["query"],x["language"],x["word"])]) for x in valid)}
    write(a.out/"matching-original-gaps.jsonl",({"id":wanted[k]["id"],"scope":k,
        "previous_spelling_hit":wanted[k]["prior_spelling_hit"],"owner_excluded":wanted[k]["owner_excluded"],
        "scientific_membership_changed":False,"candidates":matches} for k,matches in sorted(matched.items())))
    summary={"approved_seed_spellings":len(pool),"approved_seed_scopes":sum(map(len,pool.values())),
       "seeds_exclude_all_original_gaps":True,"sources":source_rows,"variants":metrics,
       "independent_test_used":False,"production_changed":False,"memberships_added":0}
    (a.out/"receipt.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    print(js(summary),flush=True)

if __name__=="__main__":
    main()

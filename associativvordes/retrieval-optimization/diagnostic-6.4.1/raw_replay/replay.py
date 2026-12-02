"""Reopen the original full de/ru editions; compare candidate methods, never decide membership."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time
from zipfile import ZipFile

PARENT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PARENT / "redo567"))
from redo_audit import key, MAP, ORIGIN
from finalize_audit import groups, walk

PIN = "1bcf5b02b997f2b202a53c059212c8b35b169ccf37b1a92785ee3f4d3d2f1d17"
REDO = "b5dab0b34de2816515d6519df1955889d21707c9f2fda8b3e03ae0510e20befc"
PARSER = "fa44d7c82fecbe4ab40bcd98a762228e8517343fee1896d8a4374ab0a4d97b4d"
LANGS = frozenset(("en","de","es","fr","it","ru"))
LATIN = frozenset(("la-med","la-vul","la-lat","la-cla","la-ecc","la-old","la-ren","la-new"))
STRONG = frozenset(("bor","bor+","lbor","slbor","obor","ubor","inh","inh+","der","der+","borrowed","learned borrowing","inherited","derived"))
REF = re.compile(r"(de|ru)wiktionary@([0-9a-f]{64}):(\d+)(?:#sense-(\d+))?")

def js(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",",":"))

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def hk(lang, word):
    if lang in LATIN:
        lang = "la"
    return key(lang, word) if lang in ("la","grc") else None

def identity(row):
    return row["query"], row["language"], row["word"]

def load():
    guard = PARENT/"closure641/guard641.zip"
    redo = PARENT/"redo567/verified.zip"
    if (sha(guard), sha(redo)) != (PIN, REDO):
        raise ValueError("Frozen experiment pin mismatch")
    with ZipFile(guard) as z:
        old = [json.loads(x) for x in z.read("guard1/all800-guarded.jsonl").splitlines()]
        anchor_rows = [json.loads(x) for x in z.read("guard1/seed-audit.jsonl").splitlines()]
    with ZipFile(redo) as z:
        parser_bytes = z.read("source-receipts/publish/current_chain_audit.py")
    if hashlib.sha256(parser_bytes).hexdigest() != PARSER:
        raise ValueError("Pinned parser mismatch")
    # Imports are from the committed, audited project parser, not from dictionary articles.
    import types
    parser = types.ModuleType("pinned_chain_parser")
    exec(compile(parser_bytes, "pinned_chain_parser.py", "exec"), parser.__dict__)
    anchors = defaultdict(list)
    for row in anchor_rows:
        if row["state"] in ("exact_source_head","documented_full_form"):
            k = hk(row["language"], row["word"])
            if k is None:
                raise ValueError("Historical anchor cannot be normalized")
            anchors[k].append(row)
    if len(old) != 800 or len({identity(x) for x in old}) != 800:
        raise ValueError("Frozen scope registry mismatch")
    return parser, anchors, old

def iter_routes(a, parser, anchors):
    lang = a.get("lang_code")
    for slot, tpl in enumerate(a.get("etymology_templates", ())):
        for kind,g in groups(tpl,lang,parser):
            for path in walk(g):
                tail = path[-1]
                for seed in anchors.get(hk(tail["language"],tail["term"]),()):
                    method = "typed_ancestry" if all(p["relation"] in STRONG for p in path) else "typed_component"
                    yield seed, method, {"template_slot":slot,"template":tpl,"kind":kind,"path":path}
    links = a.get("etymology_links", ())
    if links:
        article_text = parser.article_text(a)
        if ORIGIN.search(article_text):
            for slot, link in enumerate(links):
                if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):
                    continue
                page, sep, frag = link[1].partition("#")
                m = re.search(r"\(([^()]*)\)\s*$",frag)
                donor = MAP.get((m.group(1) if m else frag).casefold().strip()) if sep else None
                for seed in anchors.get(hk(donor,page),()):
                    yield seed,"labelled_origin",{"link_slot":slot,"link":link,"etymology_text":article_text}

def database(path):
    db = sqlite3.connect(path)
    db.executescript("""
      CREATE TABLE IF NOT EXISTS source (edition TEXT PRIMARY KEY, sha TEXT NOT NULL, report TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS route (q TEXT, lang TEXT, word TEXT, method TEXT, edition TEXT, line INTEGER,
       witness TEXT, PRIMARY KEY(q,lang,word,method,edition,line,witness)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS title (lang TEXT, word TEXT, edition TEXT, line INTEGER, article TEXT,
       PRIMARY KEY(lang,word,edition,line)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS archived (edition TEXT, line INTEGER, article TEXT,
       PRIMARY KEY(edition,line)) WITHOUT ROWID;
    """)
    return db

def source_scan(db, edition, path, locked, anchors, parser, titles, references):
    digest=sha(path)
    if digest!=locked[0]:
        raise ValueError(f"{edition}: source pin mismatch: {digest}")
    if db.execute("SELECT 1 FROM source WHERE edition=? AND sha=?",(edition,digest)).fetchone():
        return
    t=time.monotonic(); counts=Counter(); languages=Counter()
    with db, gzip.open(path,"rb") as inp:
        for i,raw in enumerate(inp,1):
            if i%500000==0:
                print(f"{edition}: {i:,} lines",flush=True)
            a=json.loads(raw)
            lang,word=a.get("lang_code"),a.get("word")
            languages[lang or "unknown"]+=1
            keep_title=(lang,word) in titles
            keep_reference=i in references
            routes=list(iter_routes(a,parser,anchors)) if lang in LANGS and word else []
            if not (routes or keep_title or keep_reference):
                continue
            base={"raw_sha256":hashlib.sha256(raw).hexdigest(),"source_sha256":digest,"edition":edition,"line":i,
                  "language":lang,"word":word,"pos":a.get("pos"),"glosses":[s.get("glosses",[]) for s in a.get("senses",())]}
            if keep_reference or keep_title:
                record={**base,"etymology_text":parser.article_text(a),"etymology_templates":a.get("etymology_templates",[]),
                        "etymology_links":a.get("etymology_links",[])}
                if keep_title:
                    counts["attested_titles"]+=1
                    db.execute("INSERT INTO title VALUES (?,?,?,?,?)",(lang,word,edition,i,js(record)))
                if keep_reference:
                    counts["reopened_archive_lines"]+=1
                    db.execute("INSERT INTO archived VALUES (?,?,?)",(edition,i,js(record)))
            for seed,method,proof in routes:
                before=db.total_changes
                db.execute("INSERT OR IGNORE INTO route VALUES (?,?,?,?,?,?,?)",
                    (seed["query"],lang,word,method,edition,i,js({**base,"anchor":seed,"proof":proof})))
                counts[method]+=db.total_changes-before
        if i!=locked[1]:
            raise ValueError(f"{edition}: line census {i} does not match {locked[1]}")
        rec={"edition":edition,"sha256":digest,"lines":i,"languages":dict(languages),"evidence_counts":dict(counts),
             "seconds":round(time.monotonic()-t,3)}
        db.execute("INSERT INTO source VALUES (?,?,?)",(edition,digest,js(rec)))
        print(edition,js(rec),flush=True)

def write(path,rows):
    temp=path.with_suffix(".tmp")
    with temp.open("w",encoding="utf-8") as out:
        for r in rows:
            out.write(js(r)+"\n")
    temp.replace(path)

def finish(db,old,out):
    old_rows=[]; metrics=defaultdict(Counter); novel=set(); prior=set()
    for r in old:
        q,l,w=identity(r)
        was=not r["remaining_after_extended"] or r["guarded_typed_new_after_extended"]
        if was:
            prior.add(r["id"])
        found=defaultdict(list)
        for method, x in db.execute("SELECT method,witness FROM route WHERE (q,lang,word)=(?,?,?) ORDER BY method,edition,line,witness",(q,l,w)):
            found[method].append(json.loads(x))
        titles=[json.loads(x[0]) for x in db.execute("SELECT article FROM title WHERE (lang,word)=(?,?) ORDER BY edition,line",(l,w))]
        archive=[]
        for e,p,i,s in iter_refs(r):
            a=db.execute("SELECT article FROM archived WHERE edition=? AND line=?",(e,i)).fetchone()
            if a:
                raw=json.loads(a[0])
                if raw["source_sha256"]!=p:continue
                archive.append({"requested_sense_slot":int(s) if s else None,
                    "exact_headword":(l,w)==(raw["language"],raw["word"]),"record":raw})
        for method, witnesses in found.items():
            m=metrics[method];m["overlap_800"]+=1
            if r["owner_excluded"]:m["known_exclusions_hit"]+=1
            elif not was:
                m["new_spelling_hits"]+=1
                if any(a["pos"]==r["pos"] for a in witnesses):m["same_pos_new_hits"]+=1
                novel.add(r["id"])
        old_rows.append({**r,"raw_candidate_routes":found,
            "raw_titles":titles,"archive_source_records":archive,
            "prior_spelling_hit":was,"new_raw_spelling_hit":r["id"] in novel,
            "full_replay_status":"candidate_has_full_source_route" if found else
                "exact_title_no_guarded_route" if titles else "exact_title_not_found_in_replayed_editions",
            "canonical_membership_changed":False})
    if len(prior)!=257:
        raise ValueError(f"prior union changed: {len(prior)}")
    for method,n in db.execute("SELECT method,count(*) FROM (SELECT DISTINCT q,lang,word,method FROM route) GROUP BY method"):
        metrics[method]["raw_pairs"]=n
    write(out/"development-800.jsonl",old_rows)
    write(out/"route-candidates.jsonl",({"query":q,"language":l,"word":w,"method":m,
        "status":"candidate_only","witness":json.loads(x)} for q,l,w,m,x in db.execute(
        "SELECT q,lang,word,method,witness FROM route ORDER BY q,lang,word,method,edition,line,witness")))
    report={"schema":"interal/6.4.1/raw-source-replay/1","sources":[json.loads(x[0]) for x in db.execute("SELECT report FROM source ORDER BY edition")],
        "development_size":7108,"previous_extended_coverage":6308+len(prior),
        "raw_union_new_spelling_hits":len(novel),"extended_with_raw_candidate_coverage":6308+len(prior|novel),
        "novel_by_language":dict(Counter(r["language"] for r in old_rows if r["new_raw_spelling_hit"])),
        "remaining_by_disposition":dict(Counter(r["archival_disposition"] for r in old_rows if not r["prior_spelling_hit"] and not r["new_raw_spelling_hit"])),
        "new_archived_exact_title_matches_with_reference":sum(any(a["exact_headword"] for a in r["archive_source_records"]) for r in old_rows),
        "methods":{k:dict(v) for k,v in sorted(metrics.items())},"canonical_memberships_added":0,
        "independent_test_used":False,"scientific_false_positive_rate":None,"production_changed":False,
        "output_pins":{p.name:sha(p) for p in sorted(out.glob("*.jsonl"))}}
    write(out/"receipt.json",[report]);print(js(report),flush=True)

def iter_refs(row):
    for e in row.get("archive_evidence",[]):
        if e.get("field")=="sources" and e.get("raw_text"):
            for name,pin,line,sense in REF.findall(e["raw_text"]):
                yield name,pin,int(line),sense

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--de",type=Path,required=True);p.add_argument("--ru",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--kaikki-dir",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    parser,anchors,old=load()
    locks=json.loads((PARENT/"receipt.json").read_text())["inputs"]["Wiktextract"]
    db=database(a.out/"replay.sqlite")
    titles={(r["language"],r["word"]) for r in old}
    refs=defaultdict(set)
    for row in old:
        for e,h,n,_ in iter_refs(row):
            if h==locks[e][0]:refs[e].add(n)
    for e in ("de","ru"):
        source_scan(db,e,getattr(a,e),locks[e],anchors,parser,titles,refs[e])
    if a.kaikki_dir:
        editions = json.loads((PARENT/"edition-ledger/receipt.json").read_text())["languages"]
        for lang, metadata in sorted(editions.items()):
            source_scan(db,"enwiktionary-"+lang,a.kaikki_dir/(lang+".gz"),
                        (metadata["source"]["sha256"],metadata["census"]),anchors,parser,titles,set())
    finish(db,old,a.out)

if __name__=="__main__":
    main()

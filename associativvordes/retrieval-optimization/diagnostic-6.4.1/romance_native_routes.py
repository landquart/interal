"""One exact documented native or historical link in the ES/IT/FR editions."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from unicodedata import normalize

from explicit_prose_routes import HERE, WORD, POS_MAP, encode, hk, load_frame, stem_key
from anchored_derivatives import seeds
from raw_replay.replay import load
from reconcile_archives import stage02_records
from retrieval import check_pin, open_snapshot, proposal_present

SOURCE = {
 "es":"206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1",
 "it":"075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80",
 "fr":"33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c",
}
START = {
 "es": (
    ("historical","la",r"Del (?:bajo )?latín(?: medieval| vulgar| clásico| tardío)? "),
    ("historical","grc",r"Del griego (?:antiguo|clásico)[, ]+"),
    ("derivative","es",r"(?:Derivado|Derivada|Derivación) de "),
    ("affix","es",r"De ",r"(?=\s+y (?:el sufijo|el prefijo)\b)"),
 ),
 "it": (
    ("historical","la",r"(?:derivato )?dal latino(?: classico| volgare| medievale| tardo)? "),
    ("historical","grc",r"(?:derivato )?dal greco antico "),
    ("derivative","it",r"(?:derivato|derivazione|diminutivo|accrescitivo) (?:da|di|dal|del) "),
    ("compound","it",r"composto da ",r"(?=\s+e (?:da |di )?)"),
 ),
 "fr": (
    ("historical","la",r"Du (?:bas )?latin(?: classique| médiéval| populaire| ecclésiastique)? "),
    ("historical","grc",r"Du grec ancien "),
    ("derivative","fr",r"(?:Dérivé|Dérivée|Déverbal|Diminutif) de "),
    ("compound","fr",r"Composé de ",r"(?=\s+et de\b)"),
 ),
}
FRAG = {"es":{"es","español"},"it":{"it","italiano"},"fr":{"fr","français"},
        "la":{"la","latín","latino","latin"},"grc":{"grc","griego antiguo","griego clásico","greco antico","grec ancien"}}
RULES = {l:[(r[0],r[1],re.compile(r"^\s*"+r[2]+rf"(?P<term>{WORD})(?![\w-])"+(r[3] if len(r)>3 else ""), re.I))
            for r in rules] for l,rules in START.items()}


def links(lang, head, texts, raw):
    if not isinstance(texts,list) or len(texts)!=1 or not isinstance(texts[0],str):
        return
    for how, donor, rx in RULES[lang]:
        m=rx.match(texts[0])
        if m is None:continue
        term=normalize("NFC",m["term"])
        for slot, link in enumerate(raw):
            if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
            display,target=link
            if normalize("NFC",display)!=term:continue
            title,sep,frag=target.partition("#")
            title=normalize("NFC",title)
            if sep and frag.casefold() not in FRAG[donor]:continue
            if donor==lang:
                if title!=term or title==head:continue
                key=stem_key(lang,title)
            else:
                # The labelled donor must link to the same full form, not a homograph
                # in another language or a lexicographic lemma inferred from inflection.
                key=hk(donor,title)
                if key is None or key!=hk(donor,term):continue
            if key:yield how,key,slot,[display,target],m[0].strip()


def scan(lang,path,native,historical):
    t=time.monotonic();pin=SOURCE[lang]; check_pin(path,pin)
    pairs={}; heads=set(); n=0
    with gzip.open(path,"rb") as f:
        for n,raw in enumerate(f,1):
            a=json.loads(raw)
            if a.get("lang_code")!=lang:continue
            word=a.get("word");pos=POS_MAP.get(a.get("pos"))
            if not pos or not stem_key(lang,word):continue
            if not a.get("senses") or all(({"form-of","alt-of"} & set(x.get("tags",()))) or x.get("form_of") or x.get("alt_of") for x in a["senses"]):
                continue
            heads.add((word,pos))
            for how,key,slot,link,construction in links(lang,word,a.get("etymology_texts"),a.get("etymology_links",())):
                pool=native.get(key,()) if key[0]==lang else historical.get(key,())
                for q in sorted({s["query"] for s in pool}):
                    pairs.setdefault((q,lang,word,pos,how),{"query":q,"language":lang,"word":word,"pos":pos,"method":how,
                        "status":"candidate_only","line":n,"pin":pin,"raw_sha256":sha256(raw).hexdigest(),
                        "key":list(key),"link_slot":slot,"link":link,"construction":construction})
    return lang,pairs,heads,n,round(time.monotonic()-t,3)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("es","it","fr","inputs","accepted","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    frame=load_frame(HERE/"reconciled-800.jsonl.gz")
    approved,pin=stage02_records(a.accepted)
    _,historical,_=load()
    with open_snapshot(a.inputs) as db:
        native=seeds(db,approved,{r["id"] for r in frame})
        exclusions=set(db.execute("""SELECT d.family_id,e.language,e.word FROM owner_decision d
            JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'""").fetchall())
    old={x["id"] for x in json.loads((HERE/"explicit-prose-results"/"receipt.json").read_text())["hits"]}
    pending={(r["family"].replace(":family:",":element:",1),r["language"],r["word"]):r for r in frame
             if not r["spelling_candidate_after_derivatives"] and r["id"] not in old}
    covered=defaultdict(list); by_method=defaultdict(set); wrong=defaultdict(set); neg=defaultdict(set); proof={}; census={}
    a.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool, open_snapshot(a.inputs) as db:
        jobs=[pool.submit(scan,l,getattr(a,l),{k:v for k,v in native.items() if k[0]==l},historical) for l in SOURCE]
        for j in jobs:
            l,ps,heads,n,seconds=j.result()
            b={k[:3] for k in ps}; new=set(k for k in b if not proposal_present(db,k))
            missing_titles=[r for r in pending.values() if r["language"]==l and r["source_scan_state"]=="exact_title_not_found_in_replayed_editions"]
            newly_attested=[r["id"] for r in missing_titles if (r["word"],POS_MAP.get(r["pos"])) in heads]
            census[l]={"source_lines":n,"seconds":seconds,"candidate_pairs":len(b),"outside_four_base_layers":len(new),
                       "newly_attested_exact_head_and_pos":sorted(newly_attested)}
            body=b"".join((encode(v)+"\n").encode() for v in sorted(ps.values(),key=encode))
            (a.out/(l+"-routes.jsonl.gz")).write_bytes(gzip.compress(body,mtime=0))
            proof[l]=sha256(body).hexdigest()
            for (q,l,w,pos,how),v in sorted(ps.items()):
                k=(q,l,w); by_method[l,how].add(k)
                if (q.replace(":element:",":family:",1),l,w) in exclusions:
                    neg[l,how].add(k);continue
                r=pending.get(k)
                if r is None or r["archive_status"] in {"later_exclusion","frequency_only_hold"}:continue
                if POS_MAP.get(r["pos"])!=pos:
                    wrong[l,how].add(r["id"]);continue
                covered[r["id"]].append(v)
    receipt={"status":"diagnostic_only","sources":SOURCE,"seed_table_sha256":pin,"editions":census,"uncompressed_sha256":proof,
             "candidate_pairs_by_method":{"/".join(k):len(v) for k,v in by_method.items()},
             "excluded_spelling_overlaps_by_method":{"/".join(k):len(v) for k,v in neg.items()},
             "wrong_pos_remaining_overlaps_by_method":{"/".join(k):len(v) for k,v in wrong.items()},
             "remaining_matches_with_pos":len(covered),"hits":dict(covered),"canonical_memberships_added":0,
             "independent_test_used":False,"production_changed":False}
    (a.out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in receipt.items() if k!="hits"},ensure_ascii=False))
if __name__=="__main__":
    main()

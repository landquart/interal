"""Measure exact, directed prose links over pinned native dictionary editions.
Resolve family candidates from frozen pre-existing anchors only. Development gaps
are joined after route generation; candidates are not membership evidence.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import time
import unicodedata
from zipfile import ZipFile

from anchored_derivatives import seeds, stem_key, POS_MAP
from raw_replay.replay import hk, load as historical_anchors
from reconcile_archives import stage02_records
from retrieval import check_pin, digest, open_snapshot

HERE = Path(__file__).parent
GAPS_PIN = "9cd865745cee3d46e70fa5381e339da074b035b6996e0a8b3ce5cb7fe0a399e2"
NATIVE_PINS = {
    "de": ("3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe",1344153),
    "ru": ("98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da",2737018),
}
WORD = r"[^\W\d_]+(?:[-’'][^\W\d_]+)*"
BND = r"(?![\w-])"
DE_POS = r"(?:(?:dem |der )?(?P<base_pos>Adjektiv|Substantiv|Verb|Adverb|Stamm)\s+)?"
RULES = {
  "de": [
    ("native_derivation","de",re.compile(r"\bAbleitung(?:\s*\(\w+\))?\s+(?:von|vom|aus)\s+"+DE_POS+rf"(?P<term>{WORD}){BND}\s+mit\s+(?:dem|der)\s+(?:Ableitungsmorphem|Präfix|Suffix|Derivatem)",re.I)),
    ("native_compound","de",re.compile(r"\b(?:Determinativkompositum|Kompositum)\s+aus\s+(?:(?:dem|der)\s+(?:Stamm des Wortes|Adjektiv|Substantiv|Verb|Adverb)\s+)?"+rf"(?P<term>{WORD}){BND}(?=\s+und\b|\s*\()",re.I)),
    ("historical_direct","la",re.compile(r"\bvon\s+(?:gleichbedeutend\s+)?lateinisch\s+"+rf"(?P<term>{WORD}){BND}",re.I)),
    ("historical_direct","grc",re.compile(r"\bvon\s+(?:gleichbedeutend\s+)?altgriechisch\s+"+rf"(?P<term>{WORD}){BND}",re.I)),
  ],
  "ru": [
    ("native_derivation","ru",re.compile(r"(?:^|\n|\[\d+\]\s*)(?:Образовано\s+от\s+|От\s+(?P<base_pos>сущ|гл|прил)\.\s*)"+rf"(?P<term>{WORD}){BND}",re.I)),
    ("historical_direct","la",re.compile(r"(?:^|\n|\[\d+\]\s*)(?:(?:Происходит\s+)?от|Из)\s+лат\.\s*"+rf"(?P<term>{WORD}){BND}",re.I)),
    ("historical_direct","grc",re.compile(r"(?:^|\n|\[\d+\]\s*)(?:(?:Происходит\s+)?от|Из)\s+(?:др\.-греч\.|древнегреческого)\s*"+rf"(?P<term>{WORD}){BND}",re.I)),
  ],
}


BASE_POS = {"adjektiv":"adj","substantiv":"noun","verb":"verb","adverb":"adv","сущ":"noun","гл":"verb","прил":"adj"}

def links(lang, head, text, raw_links):
    """Match only the operand of an explicit construction and its exact link."""
    if lang not in RULES or not isinstance(text,str) or not text or not raw_links:
        return
    for method, donor, rx in RULES[lang]:
        for m in rx.finditer(text):
            term=unicodedata.normalize("NFC",m["term"])
            for i,link in enumerate(raw_links):
                if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):
                    continue
                display,target=link
                if unicodedata.normalize("NFC",display)!=term:
                    continue
                title,sep,frag=target.partition("#")
                if donor==lang and (sep or unicodedata.normalize("NFC",title)!=term or term==head):
                    continue
                if donor!=lang and sep:
                    names={"la":{"latein","латинский","латинский язык"},"grc":{"altgriechisch","древнегреческий","древнегреческий язык"}}
                    name=re.search(r"\(([^()]*)\)\s*$",frag)
                    if (name.group(1) if name else frag).casefold().strip() not in names[donor]:
                        continue
                k=stem_key(donor,title) if donor==lang else hk(donor,title)
                if k:
                    yield method,k,{"link_slot":i,"link":link,"construction":m[0].strip(),
                                    "cited_base_pos":BASE_POS.get((m.groupdict().get("base_pos") or "").casefold())}


def load_frame(path):
    with gzip.open(path,"rb") as f:
        b=f.read()
    if sha256(b).hexdigest()!=GAPS_PIN:
        raise ValueError("development gap frame checksum changed")
    rows=list(map(json.loads,b.splitlines()))
    if len(rows)!=800 or len({r["id"] for r in rows})!=800:
        raise ValueError("unexpected held scopes")
    return rows


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def scan(edition,path,parser,native,historical):
    pin,count=NATIVE_PINS[edition]
    check_pin(path,pin)
    records={}; edges=[]; t=time.monotonic(); i=0
    with gzip.open(path,"rb") as f:
        for i,raw in enumerate(f,1):
            a=json.loads(raw)
            if a.get("lang_code")!=edition or not a.get("etymology_links"):
                continue
            word=a.get("word"); pos=POS_MAP.get(a.get("pos"))
            if not pos or not stem_key(edition,word):
                continue
            for method,key,link in links(edition,word,parser.article_text(a),a["etymology_links"]):
                pool=native.get(key,()) if key[0]==edition else historical.get(key,())
                if not pool and (method!="native_derivation" or not link["cited_base_pos"]):
                    continue
                witness={"language":edition,"word":word,"method":method,"pos":pos,
                         "anchor":list(key),"status":"candidate_only","line":i,"source_sha256":pin,
                         "raw_sha256":sha256(raw).hexdigest(),**link}
                if method=="native_derivation" and link["cited_base_pos"]:
                    edges.append(witness)
                for q in sorted({s["query"] for s in pool}):
                    k=q,edition,word,method,pos
                    records.setdefault(k,{"query":q,**witness})
    if i!=count:
        raise ValueError(f"{edition}: unexpected line count {i}")
    # Two explicitly linked native derivations, with a stated POS at the join.
    # Do not extend ambiguous intermediate family assignments or iterate again.
    intermediates=defaultdict(list)
    for r in records.values():
        if r["method"]=="native_derivation":
            intermediates[r["word"],r["pos"]].append(r)
    for edge in edges:
        base=edge["anchor"][1]
        supports=intermediates.get((base,edge["cited_base_pos"]),())
        if len({r["query"] for r in supports})!=1:
            continue
        predecessor=supports[0]
        if predecessor["anchor"][1]==edge["word"] or predecessor["line"]==edge["line"]:
            continue
        q=predecessor["query"]
        k=q,edition,edge["word"],"native_derivation_2hop",edge["pos"]
        if (q,edition,edge["word"],"native_derivation",edge["pos"]) not in records:
            records.setdefault(k,{**edge,"query":q,"method":"native_derivation_2hop","via":predecessor})
    return list(records.values()),round(time.monotonic()-t,3)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("de","ru","inputs","accepted","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    frame=load_frame(HERE/"reconciled-800.jsonl.gz")
    approved,pin=stage02_records(a.accepted)
    with open_snapshot(a.inputs) as db:
        native=seeds(db,approved,{r["id"] for r in frame})
        exclusions=set(db.execute("""SELECT d.family_id,e.language,e.word FROM owner_decision d
            JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'""").fetchall())
    parser,historical,_=historical_anchors()
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    merged=[];seconds={}
    for l in ("de","ru"):
        route_path=out/(l+"-routes.jsonl")
        # A completed edition can be replayed via a receipt; incomplete runs don't publish a checkpoint.
        result,seconds[l]=scan(l,getattr(a,l),parser,native,historical)
        body="".join(encode(r)+"\n" for r in sorted(result,key=encode))
        temp=route_path.with_suffix(".tmp");temp.write_text(body,encoding="utf-8");temp.replace(route_path)
        merged.extend(result)
    pending={(r["family"].replace(":family:",":element:",1),r["language"],r["word"]):r for r in frame
             if not r["spelling_candidate_after_derivatives"]}
    combined=defaultdict(set); hits={}; excl=defaultdict(set); no_pos=defaultdict(set)
    for r in merged:
        query,l,w,method=(r[k] for k in ("query","language","word","method"))
        k=query,l,w
        combined[method].add(k)
        if (query.replace(":element:",":family:",1),l,w) in exclusions:
            excl[method].add(k)
        if k not in pending:continue
        miss=pending[k]
        if miss["archive_status"] in {"later_exclusion","frequency_only_hold"}:continue
        if POS_MAP.get(miss["pos"])!=r["pos"]:
            no_pos[method].add(miss["id"]);continue
        hits.setdefault(miss["id"],[]).append(r)
    receipt={"status":"diagnostic_only","source_lines":{k:v[1] for k,v in NATIVE_PINS.items()},
             "seconds":seconds,"candidate_pairs":{k:len(v) for k,v in combined.items()},
             "known_excluded_spelling_overlaps":{k:len(excl[k]) for k in combined},
             "wrong_pos_remaining_overlaps":{k:len(no_pos[k]) for k in combined},
             "remaining_matches_with_pos":len(hits),
             "by_language":dict(Counter(pending[(v[0]["query"],v[0]["language"],v[0]["word"])]["language"] for v in hits.values())),
             "hits": [{"id":k,"witnesses":v} for k,v in sorted(hits.items())],
             "seed_table_sha256":pin,"source_outputs":{l:digest(out/(l+"-routes.jsonl")) for l in ("de","ru")},
             "canonical_memberships_added":0,"independent_test_used":False,"production_changed":False}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in receipt.items() if k!="hits"},ensure_ascii=False))
if __name__=="__main__":
    main()

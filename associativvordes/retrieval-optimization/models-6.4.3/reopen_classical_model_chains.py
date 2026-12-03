"""Recover independently documented directed Latin chains for archive model scopes.

The first donor must be bound to the exact native reading. A Latin head is
not a model assignment. Only explicit unambiguous dictionary ancestry is
traversed; homographs, relative 'id.' references and indirect roots stay open.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import unicodedata as U
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import POS,normal,readings

LS_PIN="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
LS_URL="https://github.com/PerseusDL/lexica/tree/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls"
LAT={"la","la-lat","la-med","la-vul","la-new"}
TYPED={"bor","bor+","borrowed","lbor","lbor+","slbor","inh","inh+","der","der+"}
E=re.compile(rb'<entryFree\b[^>]*\bid="([^"]+)"[^>]*>.*?</entryFree>',re.S)
H=re.compile(rb'<orth lang="la" extent="full">([^<]+)</orth>')
WN=re.compile(r'^[a-z]+$')
SEQ=re.compile(r'^(?:(?:from|of)\s+)?([a-z]+)(?:[,;]\s*(?:from|of)\s+([a-z]+))?$')
ALTERNATIVE=re.compile(r"\b(or from|or possibly from|compare (?:with )?(?:late )?latin|compare the (?:late )?latin|compared? (?:with|to) (?:late )?latin)\b",re.I)
QUALIFIERS={"id","idem","ibid","cf","see","compare","root","same","ante","supra","infra","probably"}

def latin(w):
    return "".join(c for c in U.normalize("NFD",w.casefold().strip()) if not U.combining(c)).replace("j","i").replace("v","u").replace("æ","ae").replace("œ","oe")

def stated_parents(text):
    norm=latin(text).removesuffix(".").strip()
    match=SEQ.fullmatch(norm)
    if not match:return ()
    parents=tuple(x for x in match.groups() if x)
    return () if any(x in QUALIFIERS for x in parents) else parents

def read_classical(path):
    if digest(path)!=LS_PIN:raise ValueError("wrong exact Latin edition")
    raw=path.read_bytes(); heads=defaultdict(list)
    for e in E.finditer(raw):
        body=e[0]; head=H.search(body)
        if not head:continue
        word=unescape(head[1].decode());norm=latin(word)
        if not WN.fullmatch(norm):continue
        # Locate only the entry ancestry note, not later sense-level comparisons.
        first=re.split(rb"<sense\b",body,maxsplit=1)[0]
        names=re.findall(rb"<etym(?:\s[^>]*)?>(.*?)</etym>",first,re.S)
        desc=unescape(re.sub("<[^>]+>","",names[0].decode()).strip()) if len(names)==1 else ""
        heads[norm].append(dict(entry=e[1].decode(),word=word,
             byte_sha256=sha256(body).hexdigest(),documentary_etymon_text=desc,
             stated_parent_keys=stated_parents(desc)))
    return heads

def direct_latin(ar):
    # The article's order is maintained. A subsequent ancestor mention can
    # corroborate a chain but cannot replace an unattested immediate donor.
    roots=[]
    for slot,t in enumerate(ar["etymology_templates"]):
        a=t["args"]; raw=a.get("3","")
        if t["name"] not in TYPED or a.get("2") not in LAT:continue
        if a.get("1") not in {ar["language"],"frm","fro","xno","it","la","es","en","enm"}:continue
        key=latin(raw)
        if WN.fullmatch(key) and key not in {x["key"] for x in roots}:
            roots.append(dict(key=key,source_language=a["2"],recorded_form=raw,template=t["name"],slot=slot))
    return roots

def traverse(heads,key):
    path=[]; seen=set()
    while True:
        if key in seen:return path,"cyclic_or_self_reference"
        seen.add(key)
        val=heads.get(key,[])
        if not val:return path,"not_in_exact_classical_edition"
        if len(val)!=1:return path,"multiple_classical_homographs"
        v=val[0]; path.append(v)
        if not v["stated_parent_keys"]:return path,"no_simple_explicit_parent_in_classical_entry"
        key=v["stated_parent_keys"][0]
        if len(path)>15:raise ValueError("unexpected depth in strict dictionary path")

def run(work,base,member,lewis):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("scope input changed")
    heads=read_classical(lewis)
    intake=json.loads((work/"archive-model-article-receipt.json").read_text())
    raw=gzip.decompress((work/"archive-model-article-options.jsonl.gz").read_bytes())
    if intake["uncompressed_sha256"]!=sha256(raw).hexdigest():raise ValueError("article bytes changed")
    with sql(member) as d:
        metadata={i:(p,st,json.loads(b)) for i,p,st,b in d.execute("SELECT id,pos,archive_status,document_json FROM archive_evidence")}
    out=[];hits=[];t=Counter()
    for a in map(json.loads,raw.splitlines()):
        rid=a["archive_id"];o=metadata.get(rid.split(":")[-1]);native=[]
        state="no_confirmed_archival_source_scope"
        if o and o[1]=="confirmed":
            p,_,meta=o;gloss=normal(meta.get("sense") or "")
            for article in a["article_options"]:
                if POS.get(p.lower())!=article["pos"] or not gloss:continue
                for slot in readings(article):
                    if gloss in {normal(g) for g in slot["glosses"]}:
                        native.append((article,slot))
            if len(native)!=1:state="no_unique_native_article_slot"
            else:
                article,slot=native[0];donors=direct_latin(article)
                if not donors:state="exact_native_slot_without_structured_latin_donor"
                else:
                    chain,stop=traverse(heads,donors[0]["key"])
                    affirm={latin(x["word"]) for x in chain}
                    affirm|={h for x in chain for h in x["stated_parent_keys"]}
                    unlinked=[d for d in donors[1:] if d["key"] not in affirm]
                    if ALTERNATIVE.search(article["etymology_text"] or ""):state="classical_route_marked_alternative_or_comparison"
                    elif not chain:state=stop
                    elif len(chain)==1:state="independent_single_historical_head"
                    elif unlinked:state="explicit_classical_edge_but_remaining_donor_clause_unlinked"
                    else:state="independent_directed_classical_chain_on_exact_native_scope"
                    hits.append({k:a[k] for k in ("archive_id","archive_model_id","family","language","word","lexeme","sense")}|
                        dict(native_locus=[article["pin"],article["line"],slot["slot"],article["raw_sha256"]],
                             archived_pos=p,native_etymology=article["etymology_text"],latin_mention_sequence=donors,
                             classical_chain=chain,unlinked_latin_mentions=unlinked,stop=stop,status=state,
                             model_assigned=False,membership_changed=False))
        t[a["language"],state]+=1
        out.append(dict(archive_id=rid,language=a["language"],family=a["family"],word=a["word"],status=state))
    state=dict(Counter(x["status"] for x in out))
    if len(out)!=8224:raise ValueError("unexpected count")
    r=dict(source=LS_URL,global_latin_edition_sha256=LS_PIN,latin_head_keys=len(heads),archive_scopes=len(out),
           typed_exact_native_scopes=len(hits),statuses=state,
           per_language=[[l,s,n] for (l,s),n in sorted(t.items())],
           exact_route_sha256=dump(work/"classical-exact-model-route-evidence.jsonl.gz",hits),
           scope_inventory_sha256=dump(work/"classical-model-route-census.jsonl.gz",out),
           production_changed=False,representative_assigned=False)
    (work/"classical-model-route-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in r.items() if k!="per_language"},flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.lewis)

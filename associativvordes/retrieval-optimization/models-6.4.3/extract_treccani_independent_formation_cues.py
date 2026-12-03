"""Map publisher-visible Italian article antecedents to archived exact head and POS without assuming a lineage."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote,unquote,urlsplit
from lxml import html
from audit_it_treccani_primary_heads import norm
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

URL="https://www.treccani.it/vocabolario/"
LAT=re.compile(r"^(?:dal|del|lat\.)\s+(?:lat\.?\s+)?(?:(?:tardo|mediev\.|volg\.)\s+)?[\*]?([\wāēīōūăĕĭŏŭ-]+)",re.I)
ITAL=re.compile(r"^(?:der\.\s+di|derivato\s+di|derivato\s+da)\s+([\w-]+)",re.I)
VAR=re.compile(r"\b(?:forse|probabilmente|incerto|oppure|secondo|non si sa|alternativ[oa])\b",re.I)
POS={ "noun":re.compile(r"\bs\.\s*[mf]\.",re.I),"adj":re.compile(r"\bagg\.",re.I),
      "verb":re.compile(r"\bv\.\s*(?:tr\.|intr\.)",re.I),"adv":re.compile(r"\bavv\.",re.I)}
def body(raw,url):
    d=html.fromstring(raw);j=d.xpath("//script[@id='__NEXT_DATA__']/text()")
    can=d.xpath("//link[@rel='canonical']/@href")
    if len(can)!=1 or norm(unquote(urlsplit(can[0]).path).rstrip("/"))!=norm(unquote(urlsplit(url).path).rstrip("/")):
        return "nonexact"
    if not j:return None
    rawbody=json.loads(j[0])["props"].get("pageProps",{}).get("data",{}).get("content")
    if not isinstance(rawbody,str) or not rawbody:return None
    block=html.fragment_fromstring(rawbody,create_parent="div")
    heads=block.xpath(".//*[contains(concat(' ',normalize-space(@class),' '),' tc-title ')]")
    if len(heads)!=1:return None
    for v in block.xpath("./p[position()<=4]"):
        text=" ".join(v.text_content().split())
        m=re.match(r"([^\[\]]{0,145})\[([^\[\]]{1,650})\]",text)
        if m:
            return heads[0].text_content(),m[1],m[2]
    return None

def run(w,cache,member):
    if digest(member)!=MEMBER_LOCK:raise ValueError("authority ledger changed")
    x=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(x).hexdigest()!=p["scope_sha256"]:raise ValueError("different archive ledger")
    with sql(member) as d:
        pt={i:pos for i,pos in d.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
    keys=defaultdict(list); bases=defaultdict(set)
    for a in map(json.loads,x.splitlines()):
        if a["language"]!="it" or a["authority"]!="exact_confirmed_archive_scope":continue
        if a["role"]=="base":bases[a["family"]].add(norm(a["word"]))
        elif a["role"] in ("representative","member"):
            keys[a["word"]].append([a["scope"],a["family"],pt.get(a["scope"].split(":")[-1])])
    # Freeze the currently available exact source paths before walking them.
    loc=[]
    for word in sorted(keys):
        u=URL+quote(word,safe="")+"/"; file=cache/(sha256(u.encode()).hexdigest()+".html")
        if file.is_file():loc.append((word,u,file))
    out=[];c=Counter()
    for word,u,path in loc:
        raw=path.read_bytes();b=body(raw,u)
        if b=="nonexact":c["returned_page_not_exact_current_head"]+=1;continue
        if not b:c["exact_article_without_bounded_etymology_block"]+=1;continue
        head,entry,hist=b
        if norm(head)!=norm(word):c["different_or_multivalent_publisher_head"]+=1;continue
        kinds=[p for p,r in POS.items() if r.search(entry)]
        old=[a for a in keys[word] if a[2] in kinds]
        candidate=LAT.search(hist);native=ITAL.search(hist)
        if candidate and not re.match(r"^(?:dal|del)\s+lat\b|^lat\.",hist,re.I):
            candidate=None
        leads=[]
        if candidate:leads.append(dict(kind="named_Latin_antecedent",literal=candidate[1]))
        if native:
            leads.append(dict(kind="direct_named_Italian_lemma",literal=native[1],families_for_exact_base=sorted(
                {a[1] for a in old if norm(native[1]) in bases[a[1]]})))
        if VAR.search(hist):c["sources_with_explicit_alternatives_held"]+=1
        if not old:c["current_exact_PoS_not_attested_in_etymology"]+=1
        for a in leads:c[a["kind"]]+=1
        out.append(dict(word=word,publisher_article=u,article_byte_sha256=sha256(raw).hexdigest(),
                original_etymology_sha256=sha256(hist.encode()).hexdigest(),
                current_archive_exact_PoS_scopes=old,all_archive_head_matches=keys[word],
                explicitly_alternating_documentary_derivation=bool(VAR.search(hist)),leads=leads,
                lexical_membership_assigned=False,first_formation_assigned=False,production_changed=False))
    r=dict(available_current_priority_articles=len(loc),exact_head_articles_with_intro=len(out),states=dict(c),
        official_full_scope_not_inferred=True,output_sha256=dump(w/"it-treccani-current-pos-formation-cues.jsonl.gz",out),production_changed=False)
    (w/"it-treccani-current-pos-formation-cues-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.member)

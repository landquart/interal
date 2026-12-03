"""Use publisher-scoped paragraphs for conservative native and Latin direction leads."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json,re
from pathlib import Path
from urllib.parse import unquote,urlsplit
from lxml import html
from inventory_model_frequency_scopes import dump,digest
from audit_pfeifer_headword_scope_horizon import PIN
from reopen_classical_model_chains import read_classical,latin

DIRECT=re.compile(r"(?:abgeleitet\s+von|Ableitung\s+von|gebildet\s+zu|Bildung\s+zu|auf\s+der\s+Grundlage\s+von|zusammengesetzt\s+aus|zuletzt\s+aus)\s*$",re.I)
BORROW=re.compile(r"(?:entlehnt\s+aus|Entlehnung\s+aus|Übernahme\s+(?:von|aus)|aus|zu|von|vgl\.)\s*(?:gleichbed\.\s*)?(?:mlat|spätlat|nlat|vlat|lat)\.\s*$",re.I)
MARK=re.compile(r"\b(?:vielleicht|vermutlich|wahrscheinlich|wohl|möglicherweise)\b",re.I)

def article(raw,word):
    tree=html.fromstring(raw)
    for e in tree.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' etymwb-entry ')]"):
        current=None;slot=0;result=[]
        for x in e:
            cl=x.get("class","").split()
            if "etymwb-headword" in cl:
                if current is not None:result.append(current)
                h=x.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' etymwb-orth ')]")
                current=dict(heads=[u.text_content().strip() for u in h],slot=slot,pieces=[x.tail or ""],cues=[])
                slot+=1;continue
            if current is None:continue
            s=" ".join(x.text_content().split());tail=x.tail or ""
            before=" ".join(" ".join(current["pieces"][-8:]).split())
            if "etymwb-mentioned" in cl and BORROW.search(before[-130:]) and re.fullmatch(r"[\w\-]+",s):
                current["cues"].append(dict(kind="latin_prior_lexical_term",spelling=s,comparative_only=before.lower().rstrip().endswith("vgl. lat."),
                                             ambiguous_wording=bool(MARK.search(before[-100:]))))
            if "intern" in cl and DIRECT.search(before[-110:]) and x.get("href"):
                base=unquote(urlsplit(x.get("href")).path).split("/")[-1]
                if base:
                    current["cues"].append(dict(kind="explicit_native_formation_target",spelling=base,
                                              relative_head_text=s,ambiguous_wording=bool(MARK.search(before[-100:]))))
            current["pieces"].extend([s,tail])
        if current is not None:result.append(current)
        for q in result:
            if word in q["heads"]:
                raw_s=" ".join(" ".join(q.pop("pieces")).split())
                yield dict(q,text_digest_without_redistribution=sha256(raw_s.encode()).hexdigest())

def run(w,cache,src,lewis):
    if digest(src)!=PIN:raise ValueError("wrong official headword file")
    etym=read_classical(lewis)
    p=json.loads((w/"pfeifer-exact-head-priority-articles.expanded-receipt.json").read_text())
    b=gzip.decompress((w/"pfeifer-exact-head-priority-articles.expanded.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=p["output_sha256"]:raise ValueError("expanded independent documentary snapshot changed")
    result=[];counts=Counter()
    for d in map(json.loads,b.splitlines()):
        if d["status"]!="article_names_exact_head":counts[d["status"]]+=1;continue
        name=cache/(sha256(d["url"].encode()).hexdigest()+".html")
        raw=name.read_bytes()
        if sha256(raw).hexdigest()!=d["public_article_byte_sha256"]:raise ValueError("exact official article bytes changed")
        slots=list(article(raw,d["word"]))
        if len(slots)!=1:
            counts["one_exact_editorial_paragraph_not_proved"]+=1;continue
        counts["one_exact_editorial_paragraph"]+=1
        q=slots[0];cues=[]
        for c in q["cues"]:
            k=c["kind"]
            if k=="latin_prior_lexical_term":
                h=etym.get(latin(c["spelling"]),[])
                if len(h)==1 and h[0]["stated_parent_keys"]:
                    counts["strict_classical_parent_visible"]+=1
                    c["classical_prior_locus"]=[h[0]["entry"],h[0]["byte_sha256"]]
                    c["classical_prior_parent_keys"]=h[0]["stated_parent_keys"]
                else:counts["classical_parent_not_strictly_visible"]+=1
            elif c["spelling"] not in d["active_base_terms"]:
                counts["explicit_native_route_not_an_accepted_same_family_base"]+=1
            else:
                counts["native_route_mentions_exact_existing_family_base"]+=1
                c["exact_active_same_family_base_spelling"]=True
            cues.append(c)
        result.append(dict(word=d["word"],url=d["url"],scope_ids=d["known_scopes"],independent_documentary_paragraph=q["slot"],
                           paragraph_digest=q["text_digest_without_redistribution"],historical_cues=cues,
                           lexical_identity_and_membership_automatically_granted=False,new_model_assigned=False))
    r=dict(result_status=dict(counts),known_scopes_retained=sum(len(r["scope_ids"]) for r in result),
       subject_rows=len(result),new_model_assignments=0,publication_text_redistributed=False,production_changed=False,
       output_sha256=dump(w/"pfeifer-expanded-exact-editorial-paragraph-leads.jsonl.gz",result))
    (w/"pfeifer-expanded-exact-editorial-paragraph-leads-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.source,a.lewis)

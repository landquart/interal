"""Extract bounded, independently reviewable TLFi etymological cues."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,re,unicodedata
from lxml import html
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import read_classical,latin

NATIVE=re.compile(r"\b(?:dér\.|dérivé(?:e)?|formé(?:e)?)\s+(?:de\s+|du\s+|d['’])([a-zà-ÿœæ'-]+)(?:[\s*\d]*)[;,]\s*(?:suff\.|suffixe)\s+(\(?-?[a-zà-ÿœæ]+\)?[a-zà-ÿœæ]+)",re.I)
LATION=re.compile(r"\b(?:empr\.|emprunté(?:e)?)\s+(?:au|à\s+la|du)\s+(?:bas\s+|class\.?\s+|tardif\s+|médiév\.?\s+)?lat(?:in)?\.?\s+(?:class\.?\s+|tardif\s+|médiév\.?\s+)?([a-zāēīōūăĕĭŏŭ-]+)",re.I)
AMB=re.compile(r"\b(?:peut-être|probablement|semble|hypothèse|soit|plutôt|aussi\s+possible|peut\s+aussi)\b",re.I)
def norm(s):return unicodedata.normalize("NFC",s.strip()).casefold()
def run(w,cache,lewis,tag):
    if tag and not re.fullmatch(r"[a-z0-9_-]+",tag):raise ValueError("bad stored suffix")
    tag=("."+tag) if tag else ""
    r=json.loads((w/f"fr-tlfi-priority-documentary-routes{tag}-receipt.json").read_text())
    b=gzip.decompress((w/f"fr-tlfi-priority-documentary-routes{tag}.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=r["output_sha256"]:raise ValueError("public article receipt changed")
    snap=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    bb=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(bb).hexdigest()!=snap["scope_sha256"]:raise ValueError("project native base lock changed")
    origins=defaultdict(set)
    for x in map(json.loads,bb.splitlines()):
        if x["language"]=="fr" and x["authority"] in {"exact_confirmed_archive_scope","prior_owner_working_scope"} and x["role"]=="base":
            origins[x["family"]].add(norm(x["word"]))
    lat=read_classical(lewis)
    out=[];counts=Counter()
    for q in map(json.loads,b.splitlines()):
        if q["status"]!="exact_head_and_POS_one_history":continue
        src=cache/(sha256(q["url"].encode()).hexdigest()+".html")
        a=src.read_bytes()
        if sha256(a).hexdigest()!=q["article_sha256"]:raise ValueError("public article moved from the archived witness")
        tree=html.fromstring(a)
        e,=[x for x in tree.xpath("//*[contains(concat(' ', normalize-space(@class), ' '), ' s-etymology ')]") if x.text_content().strip()]
        content=" ".join(e.text_content().split())
        if sha256(content.encode()).hexdigest()!=q["history_observation_slots"][0]["text_sha256"]:
            raise ValueError("doctoral single section locator mismatch")
        leads=[]
        for m in NATIVE.finditer(content):
            base,suffix=norm(m[1]),norm(m[2]).lstrip("-")
            fams=[f for _,f in q["exact_archive_scopes"] if base in origins[f]]
            doubtful=bool(AMB.search(content[max(0,m.start()-45):m.end()+145]))
            leads.append(dict(type="explicit_native_base_and_suffix",base=base,first_candidate_component="-"+suffix,
                base_in_exact_archive_family=fams,local_alternative_hypothesis=doubtful))
            counts["explicit_base_and_suffix_cues"]+=1
            counts["exact_declared_native_base_anchor"]+=bool(fams)
        for m in LATION.finditer(content):
            donor=latin(m[1]);h=lat.get(donor,[])
            if len(h)!=1 or not h[0]["stated_parent_keys"]:continue
            leads.append(dict(type="historical_latin_clue",donor=donor,classical_explicit_prior=h[0]["stated_parent_keys"],
                    classical_source_locus=[h[0]["entry"],h[0]["byte_sha256"]],
                    local_alternative_hypothesis=bool(AMB.search(content[max(0,m.start()-40):m.end()+120]))))
            counts["literal_classical_donor_with_independent_parent"]+=1
        if leads:counts["scoped_articles_with_independent_review_cues"]+=1
        out.append(dict(word=q["word"],exact_article=q["canonical"],scope_loci=q["exact_archive_scopes"],declared_pos=q["requested_pos"],
                        reviewed_clues=leads,first_formation_automatically_assigned=False,novel_membership_claimed=False))
    co=dict(full_current_head_cue_scan=len(out),measured_article_cues=dict(counts),approved_lexeme_assignments=0,
       no_corpus_frequency_inferred=True,output_sha256=dump(w/f"fr-tlfi-audited-exact-formation-cues{tag}.jsonl.gz",out),production_changed=False)
    (w/f"fr-tlfi-audited-exact-formation-cues{tag}-receipt.json").write_text(json.dumps(co,indent=2,sort_keys=True)+"\n")
    print(co,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","cache","lewis"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--tag",default="expanded")
    a=p.parse_args();run(a.work,a.cache,a.lewis,a.tag)

"""Find named historical donor heads in the public-domain A–F Digital Gaffiot draft."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,re
from lxml import etree as E
from audit_remaining_earliest_source_paths import locked
from audit_classical_source_presentation_gaps import normalized_heads
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import latin

PIN="b18bf5694186540f58df6f8b485f331acf83fcd05833830e03b38882dd7f5275"
SRC="https://digital-gaffiot.sourceforge.net/"
ARCHIVE="https://sourceforge.net/projects/digital-gaffiot/files/gaffiot_xml-150216.zip/download"

def select(w,lewis):
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    s=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=normalized_heads(lewis); wanted=defaultdict(list)
    for i,x in h.items():
        y=s[i]
        if x["status"]!="not_in_exact_classical_edition" or y["documented_model"] or y.get("owner_derivative_rank_exclusion") or y["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"} or y["role"]=="base":continue
        d=x["latin_mention_sequence"][0]["key"]
        if d in old or not d or d[0] not in "abcdef":continue
        wanted[d].append((i,y))
    return wanted

def run(w,source,lewis):
    if digest(source)!=PIN:raise ValueError("source edition bytes changed")
    tree=E.parse(str(source),E.XMLParser(no_network=True,resolve_entities=False))
    parts=tree.findall("./text/body/div0")
    if [p.attrib["n"] for p in parts]!=list("ABCDEF"):raise ValueError("expected partial edition A–F only")
    wanted=select(w,lewis); hits=defaultdict(list); counts={}
    for p in parts:
        entries=p.findall("./entryFree");counts[p.attrib["n"]]=len(entries)
        if not entries:raise ValueError("empty source section")
        for a in entries:
            head=a.find("./orth")
            if head is None or not isinstance(head.text,str):continue
            # A leading separator or later lexical form would change the claim.
            head=re.sub(r"^\s*\d+\s+","",head.text).strip()
            d=latin(head).replace("-","")
            if not re.fullmatch("[a-z]+",d) or d not in wanted:continue
            hits[d].append(dict(letter=p.attrib["n"],printed_first_head=head,xml_line=a.sourceline,
                entry_hash=sha256(E.tostring(a,encoding="UTF-8",with_tail=False)).hexdigest()))
    out=[dict(named_donor=d,scope=i,family=y["family"],word=y["word"],language=y["language"],
          possible_Gaffiot_1934_draft_locator=hs,lookup_not_licence_for_any_model=True)
         for d,hs in sorted(hits.items()) for i,y in wanted[d]]
    import gzip
    dv=w/"stage643-ducange-exact-alternative-medieval-coverage.jsonl.gz"
    raw=gzip.decompress(dv.read_bytes())
    expected=json.loads((w/"stage643-ducange-exact-alternative-medieval-coverage-receipt.json").read_text())["local_private_named_source_locators_sha256"]
    if sha256(raw).hexdigest()!=expected:raise ValueError("same-checkpoint medieval dictionary coverage drifted")
    duc={json.loads(z)["scoped_archive"] for z in raw.splitlines()}
    name="stage643-gaffiot1934-draft-exact-head-locators"
    p=dict(edition="1934, open draft XML by Katsuhiko Ohkubo dated 2015-02-16",
           publisher=SRC,archive=ARCHIVE,license="https://creativecommons.org/publicdomain/zero/1.0/",
           pinned_xml_sha256=PIN,scope_counts_by_letter=dict(Counter({l:sum(len(v) for k,v in wanted.items() if k[0]==l.lower()) for l in counts})),
           entries_by_letter=counts,unproofread_letters=["F"],eligible_scopes=sum(map(len,wanted.values())),
           distinct_donors_with_exact_primary_head=len(hits),scopes_with_source_locator=len(out),
           scoped_locators_not_already_found_in_ducange=sum(x["scope"] not in duc for x in out),
           production_changed=False,lookup_only_no_model_promotions=True,included_letters=list("ABCDEF"),
           output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(json.dumps(p,indent=2))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.lewis)

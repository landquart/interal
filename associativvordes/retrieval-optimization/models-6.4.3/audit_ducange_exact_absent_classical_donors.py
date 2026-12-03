"""Audit named absent classical donors against the canonical medieval dictionary, locally."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from lxml import etree as E
import json,re
from inventory_model_frequency_scopes import digest,dump
from audit_remaining_earliest_source_paths import locked
from audit_classical_source_presentation_gaps import normalized_heads
from reopen_classical_model_chains import latin,LS_PIN

SRC="https://svn.code.sf.net/p/ducange/code/!svn/bc/14/xml/"
EDITION="Glossarium mediæ et infimæ latinitatis, École nationale des chartes, digital edition (2009)"
ATTRIBUTION="http://ducange.enc.sorbonne.fr/"
LICENSE="https://creativecommons.org/licenses/by-nc-nd/2.0/fr/"
TEI="{http://www.tei-c.org/ns/1.0}"
ID="{http://www.w3.org/XML/1998/namespace}id"
WN=re.compile(r"[a-z]+")
def scan(paths,keys):
    found=defaultdict(list);v={};n=0
    for p in paths:
        k=digest(p);counts=Counter()
        for _,e in E.iterparse(str(p),events=("end",),tag=TEI+"entry",resolve_entities=False,no_network=True):
            n+=1;eid=e.get(ID)
            if not eid:raise ValueError("original publisher omitted its expected entry id")
            head=e.xpath("./tei:dictScrap[1]/tei:form[1]",namespaces={"tei":TEI[1:-1]})
            if not head:
                counts["no_top_level_headword"]+=1
                e.clear();continue
            word=latin("".join(head[0].itertext()).strip(" ., ")).replace("-","")
            # No article ID trimming / spelling intervention is enough
            # to create a retrieved head, nor are in-text mentions.
            if WN.fullmatch(word):
                counts["exact_normalized_lexical_heads"]+=1
                if word in keys:
                    art=E.tostring(e,encoding="UTF-8",with_tail=False)
                    paragraphs=[d.get(ID) for d in e.findall(TEI+"dictScrap") if d.get(ID)]
                    found[word].append(dict(original_letter_source=p.name,entry_id=eid,
                        absolute_publisher_link=ATTRIBUTION+eid,edition_store_link=SRC+p.name,
                        entry_line=e.sourceline,entry_tei_encoding_sha256=sha256(art).hexdigest(),article_paragraph_ids=paragraphs))
            e.clear()
            while e.getprevious() is not None:del e.getparent()[0]
        v[p.name]=dict(publisher_file_sha256=k,bytes=p.stat().st_size,entry_metrics=dict(counts))
    return found,v,n
def run(w,directory,lewis):
    x=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    scopes=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    classic=normalized_heads(lewis);asked=defaultdict(list)
    for i,h in x.items():
        q=scopes[i]
        if h["status"]!="not_in_exact_classical_edition" or q["documented_model"] or q.get("owner_derivative_rank_exclusion") or q["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"} or q["role"]=="base":
            continue
        d=h["latin_mention_sequence"][0]["key"]
        if d in classic:continue
        asked[d].append((i,h,q))
    letters=set("ABCDEFGHIKLMNOPQRSTVWXYZ")
    fs=sorted(directory.glob("[A-Z].xml"))
    if {x.stem for x in fs}!=letters:raise ValueError(("insufficient canonical source letters",sorted({x.stem for x in fs}),sorted(letters)))
    y,vol,n=scan(fs,set(asked));out=[];cc=Counter()
    for key,rows in sorted(asked.items()):
        opts=y.get(key,[]);state="none_in_this_medieval_edition" if not opts else "unique_medieval_published_head_needs_first_formative_role_review" if len(opts)==1 else "several_medieval_historical_homographs_or_duplicate_editions"
        for i,h,a in rows:
            cc[a["language"],state]+=1
            if not opts:continue
            out.append(dict(scoped_archive=i,word=a["word"],family=a["family"],language=a["language"],
                source_named_donor_key=key,entrant_article_candidates=opts,scoped_current_native_source=h["native_locus"],
                research_locator_state=state,none_licensed_for_redistribution=True,word_family_member_or_model_not_promoted=True,
                no_directly_redistributed_source_text=True,production_changed=False))
    p=dict(exact_named_missing_classical_scope_count=sum(map(len,asked.values())),distinct_named_historical_forms_checked=len(asked),
        original_medieval_entry_records_scanned=n,medieval_source_files=vol,distinct_named_forms_with_head_lookup=len(y),
        medieval_lookup_by_language_and_role=[[l,v,n] for (l,v),n in sorted(cc.items())],latest_publisher=ATTRIBUTION,
        exact_archived_source_root=SRC,publication_edition=EDITION,edition_repository_revision=14,source_license=LICENSE,
        no_medieval_raw_or_derived_article_text_published=True,lookup_is_not_historical_parent_proof=True,production_changed=False)
    name="stage643-ducange-exact-alternative-medieval-coverage"
    p["local_private_named_source_locators_sha256"]=dump(w/(name+".jsonl.gz"),out)
    (w/(name+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print({k:v for k,v in p.items() if k!="medieval_source_files"})
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","directory","lewis"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.directory,z.lewis)

"""Audit exact published PDF outline destinations in the BAdW medieval Latin source."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json,re
from audit_remaining_earliest_source_paths import locked
from audit_classical_source_presentation_gaps import normalized_heads
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import latin

PUB="https://mlw.badw.de/mlw-digital/mlw-open-access.html"
ROOT="https://mlw.badw.de/fileadmin/user_upload/Files/MLW/"
ONE=re.compile("[a-z]+")
ED={
"01":("OpenAccess/MLW_vol._01-1_a-algala__CC_BY-NC_.pdf","e40add0533e00dd6b5762acacd589f72b1420f90fb67126ae5038af4b5e359ca"),
"02":("OpenAccess/MLW_vol._01-2_algebra-arbiter__CC_BY-NC_.pdf","225a3e042a80f153b08cc00991403a2065b7e4e65aabad606e51f5d230aea911"),
"03":("OpenAccess/MLW_vol._01-3_arbitra-azymus__CC_BY-NC_.pdf","50d9ad945f9d37719401e365db7750185a5a618576d4e991c08c2a48b74b10ba"),
"04":("OpenAccess/MLW_vol._01-4_b-byzantius__CC_BY-NC_.pdf","3b4a2c27961bfdaa1c13fadd213c36007fb71e681662724f8d037e4d019e7569"),
"05":("OpenAccess/MLW_vol._02-1_c-ceratium__CC_BY-NC_.pdf","0eb2348f6f9ee3a8e1a3981696a4e566b2652e58991777f0c99490929c16f13c"),
"06":("OpenAccess/MLW_vol._02-2_cerativus-commiseror__CC_BY-NC_.pdf","84dc7b8f3270352785f1300645b1a3a13311bd6fe06642e76132bcdf51b05224"),
"07":("OpenAccess/MLW_vol._02-3_commissaria-coniunctim__CC_BY-NC_.pdf","511c165db74fef97e00a3c22443a1479a46973f3459de1cd0f635635dd10a601"),
"08":("OpenAccess/MLW_vol._02-4_coniugium-cyvis__CC_BY-NC_.pdf","dd8fdac3aa14c6f3036f804beec505836229f682a5ae3926187bb4698ee2aee6"),
"09":("OpenAccess/MLW_vol._03-1_d-dyus__CC_BY-NC_.pdf","32716105462f68c15875108301282aa653ec497e8cf05b7e3617300053c82738"),
"10":("OpenAccess/MLW_vol._03-2_e-ezemenius__CC_BY-NC_.pdf","9ee7d5227f8505c0643244ba2d06ccf13f7d041571b9c03558ffb879094e18b7"),
"11":("OpenAccess/MLW_vol._04-1_f-futuritio__CC_BY-NC_.pdf","35439b4fc68f79d73e97b9471a6a04aff48b4896e1e6203ea9c54b62654aa186"),
"12":("OpenAccess/MLW_vol._04-2_g-gyrus__CC_BY-NC_.pdf","baa39d6addf0d90d068ae3c9c9765bfbf3c7ef3be05a9e1ae6c079308ea83922"),
"13":("OpenAccess/MLW_vol._04-3_h-hystrix__CC_BY-NC_.pdf","afd7dc200ea4e0093f99c1e52d7ee6d14d41d1da14f17c36afe70ba7646b6510"),
"14":("I_CC_BY-SA__MLW_vol._04_4_col._1195-2240__i-intrepidus__.pdf","faa523e058cbb8e852c501d2dcaf81c6af4358bbd5119e1dd0a3cddc91b7f77f"),
}
def safe_bookmark_components(title):
    if "(Vw" in title or title.startswith("I-"):return []
    title=re.sub(r"^\s*\d+\.\s+","",title).strip()
    spans=[x.strip().lstrip("*") for x in title.split(",")]
    # Do not interpret abbreviations, reconstructed letters, prose or
    # redirect bookmarks into lexical headwords.
    return [p for t in spans if ONE.fullmatch(p:=latin(t))]

def run(w,folder,lewis):
    import fitz
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    s=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    earlier=normalized_heads(lewis);wanted=defaultdict(list)
    for i,r in h.items():
        x=s[i]
        if r["status"]!="not_in_exact_classical_edition" or x["documented_model"] or x.get("owner_derivative_rank_exclusion") or x["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"} or x["role"]=="base":continue
        d=r["latin_mention_sequence"][0]["key"]
        if d not in earlier and d[:1] in "abcdefghi":wanted[d].append((i,x))
    found=defaultdict(list);book={}
    for ix,(path,pin) in ED.items():
        f=folder/("mlw-"+ix+".pdf")
        if digest(f)!=pin:raise ValueError("BAdW publication PDF pin changed: "+ix)
        with fitz.open(f) as pdf:
            toc=pdf.get_toc(simple=False);n=0;unres=0;nt=0
            for k,(depth,title,page,dest) in enumerate(toc,1):
                keys=set(safe_bookmark_components(title))&wanted.keys()
                if not 1<=page<=len(pdf):
                    unres+=1;nt+=len(keys);continue
                n+=1
                for key in sorted(keys):
                    found[key].append(dict(volume=ix,publisher_outline_number=k,source_page=page,source_locator=ROOT+path+f"#page={page}",
                          boundary_has_nested_form=depth>1,verified_exact_page_content_still_needed=True))
            book[ix]=dict(url=ROOT+path,digest=pin,usable_pdf_outline_destinations=n,unresolved_destination_rows=unres,
                         unresolved_wanted_name_hits=nt,pages=len(pdf))
    out=[dict(scope=i,language=x["language"],word=x["word"],family=x["family"],named_donor=d,possible_mlw_article_pages=a,
         evidence_lookup_only_not_a_first_model_or_frequency=True)
         for d,a in sorted(found.items()) for i,x in wanted[d]]
    prev=set()
    for n,k in (("stage643-georges1913-exact-head-locators","scope"),
                ("stage643-gaffiot1934-draft-exact-head-locators","scope"),
                ("stage643-ducange-exact-alternative-medieval-coverage","scoped_archive")):
        import gzip
        from hashlib import sha256
        b=gzip.decompress((w/(n+".jsonl.gz")).read_bytes());r=json.loads((w/(n+"-receipt.json")).read_text())
        expected=r.get("output_sha256") or r["local_private_named_source_locators_sha256"]
        if sha256(b).hexdigest()!=expected:raise ValueError("prior source lookup is not individually linked")
        prev.update(json.loads(z)[k] for z in b.splitlines())
    slug="stage643-mlw-exact-donor-page-locators"
    p=dict(publisher=PUB,documented_partial_catalogue_coverage="A–I (last public fascicle ends within I)",publisher_PDFs=book,
        wanted_donors=len(wanted),frozen_candidate_scopes=sum(map(len,wanted.values())),distinct_exact_donor_bookmarks=len(found),
        held_archival_scopes_with_source_page=len(out),recipient_scopes_not_found_in_three_other_lookups=sum(v["scope"] not in prev for v in out),
        source_bytes_not_redistributed=True,bookmarks_not_acceptance=True,production_changed=False,
        output_sha256=dump(w/(slug+".jsonl.gz"),out))
    (w/(slug+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in p.items() if k!="publisher_PDFs"})
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","folder","lewis"):p.add_argument("--"+a,type=Path,required=True)
    x=p.parse_args();run(x.work,x.folder,x.lewis)

"""Trace late compound branches to a pinned base without assigning them a model."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from lxml import html
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
from verify_french_independent_prefix_outside_competitors import FR_PIN

ACA="https://www.dictionnaire-academie.fr/article/"
CNRTL="https://www.cnrtl.fr/"
ED={
    "constriction":("ef8a0ff309e4b7669c1a979ee612d2dc0f04f13ae451c78e335e0e56b3e4dde9", ACA+"A9C3772",("Emprunté du bas latin constrictio","de constringere")),
    "vasoconstriction":("50a7c7a44c430802cc722c8c555b1723b89a539d74b19dc4ebb952f2896b8f89",ACA+"A9V0229",("nom féminin","Composé de vaso‑ et de constriction")),
    "vasoconstricteur":("9eecd70f17ce142eb5bef07f218b4df90cd343ca4c516c4a39727672a5834b57",ACA+"A9V0228",("adjectif","Composé de vaso‑ et de constricteur")),
    "tlfi-vaso-constriction":("bd17d96fbfc1b20f467ba5aaa88d7365e4a0c0cfaef5d1aa094a253c220c56b4",CNRTL+"definition/vaso-constriction",("VASOCONSTRICTION, VASO-CONSTRICTION","substantif féminin")),
    "tlfi-vaso-constricteur":("c70034b491723f0ecca034a7014a87212b41c3bd4b80126dcdf4c1061c7231e2",CNRTL+"etymologie/vaso-constricteur",("vaso-constrictives","de vasoconstriction*")),
}
H=("vasoconstriction","vaso-constriction","vasoconstricteur","vaso-constricteur","vasoconstrictif","vaso-constrictif","constricter","vasoconstricté")
MODEL="stage643:model:strig:fr:prefix:together:con"
ARCHIVE="et11:membership:11246"
def read_scopes(path):
    if digest(path)!=FR_PIN: raise ValueError("dictionary edition drift")
    out={x:[] for x in H}
    with gzip.open(path,"rb") as f:
        for i,b in enumerate(f,1):
            if b"constric" not in b: continue
            x=json.loads(b); w=x.get("word")
            if x.get("lang_code")!="fr" or w not in out: continue
            ss=x.get("senses",())
            relations=sorted({(k,r["word"]) for s in ss for k in ("alt_of","form_of") for r in s.get(k,()) if r.get("word")})
            lexical=sum(bool(s.get("glosses") and not s.get("form_of") and not s.get("alt_of")) for s in ss)
            out[w].append(dict(line=i,hash=sha256(b).hexdigest(),pos=x["pos"],
                               spelling_forms=sorted({t["form"] for t in x.get("forms",()) if t.get("form")}),
                               explicit_form_relations=relations,ordinary_reading_slots=lexical))
    if i!=404127: raise ValueError("incomplete raw dictionary")
    if not any(z["pos"]=="noun" and z["ordinary_reading_slots"] for z in out["vasoconstriction"]) or not any(z["pos"]=="noun" and ("alt_of","vasoconstriction") in z["explicit_form_relations"] for z in out["vaso-constriction"]):
        raise ValueError("exact currently documented hyphen alias pair not verified")
    return out

def run(w,repo,dictionary,editors):
    refs={}
    for head,(pin,url,patterns) in ED.items():
        p=editors/(head+".html")
        page=" ".join(html.fromstring(p.read_bytes()).text_content().split())
        if digest(p)!=pin or not all(m in page for m in patterns): raise ValueError("editor evidence edition changed: "+head)
        refs[head]=[url,pin]
    native=read_scopes(dictionary)
    old=load(w,"integrated-model-scope-evidence","scope_sha256")
    archive,=[r for r in old if r["scope"]==ARCHIVE]
    if archive["word"]!="constriction" or archive["documented_model"]!=MODEL: raise ValueError("expected approved exact archived strig incumbent")
    by={h:[r["scope"] for r in old if r["language"]=="fr" and r["word"]==h] for h in H}
    sources={}
    for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]:
        if s["language"]!="fr": continue
        p=repo/"frequency lists"/s["id"]
        if digest(p)!=s["sha256"]: raise ValueError("approved spelling source drift")
        sources[s["id"]]={h:v for g in json.loads(p.read_text()).values() for h,v in g.items() if h in H}
    route={
        "vasoconstriction": ("late_independently_named_vaso_compound_of_constriction",["vasoconstriction","constriction","tlfi-vaso-constriction"]),
        "vaso-constriction": ("documented_hyphen_alias_of_vasoconstriction_not_a_second_lexeme",["vasoconstriction","tlfi-vaso-constriction"]),
        "vasoconstricteur": ("late_independently_named_vaso_compound_of_constricteur",["vasoconstricteur","tlfi-vaso-constricteur"]),
        "vaso-constricteur": ("documented_hyphen_variation_check_exact_pos_while_keeping_noun_and_adjective_separate",["vasoconstricteur","tlfi-vaso-constricteur"]),
        "vasoconstrictif": ("late_adjective_from_vasoconstriction_with_if_not_from_constrictif_by_spelling",["tlfi-vaso-constricteur"]),
        "vaso-constrictif": ("historically_attested_hyphenated_adjective_late_derivative",["tlfi-vaso-constricteur"]),
    }
    out=[]
    for h in H:
        review,links=route.get(h,("pending_exact_lexical_identity_no_morphology_inferred_from_orthography",[]))
        out.append(dict(word=h,documentary_review=review,original_edition_references=[refs[x] for x in links],
                        exact_dictionary_entries=native[h],archive_scope_ids=by[h],
                        current_approved_spelling_rows={s:v[h] for s,v in sources.items() if h in v},
                        missing_approved_spelling_not_zero=[s for s,v in sources.items() if h not in v],
                        explicit_further_model_scope_review_required=True,book_frequency_not_imputed=True,
                        incumbent_reference_only=ARCHIVE,not_assigned_model_or_rank=True,production_changed=False))
    label="stage643-fr-constringere-late-compound-route-review"
    meta=dict(examined_spelling_scopes=len(out),editor_documented_spelling_scopes=len(route),archive_incumbent=ARCHIVE,
              preserved_incumbent_F=archive["frequency_F"],membership_changes=0,model_assignments=0,full_inventory_claim=False,
              production_changed=False,output_sha256=dump(w/(label+".jsonl.gz"),out))
    (w/(label+"-receipt.json")).write_text(json.dumps(meta,sort_keys=True,indent=2)+"\n")
    print(meta)
if __name__=="__main__":
    p=ArgumentParser()
    for x in ("work","repo","dictionary","editors"): p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.dictionary,a.editors)

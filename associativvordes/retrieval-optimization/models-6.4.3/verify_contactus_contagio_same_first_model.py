"""Separate Latin touch and wetting homographs before joining the recipient lineage."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_scoped_french_readings_with_classical_formations import ascii_space
from verify_english_gcide_first_models import load

M="https://www.merriam-webster.com/dictionary/"
F="https://www.cnrtl.fr/"
R="https://dle.rae.es/"
T="https://www.treccani.it/vocabolario/"
C=(
 ("11432","en","contact","touching physically",M+"contact","noun","contactus"),
 ("11436","en","contagion","spread by contact",M+"contagion","noun","contagio"),
 ("11437","en","contagious","Easily transmitted",M+"contagious","adj","contagiosus"),
 ("11446","de","Kontakt","контакт","https://www.duden.de/rechtschreibung/Kontakt","noun","contactus"),
 ("11455","fr","contact","контакт",F+"etymologie/contact","nom","contactus"),
 ("11459","fr","contagion","Propagation d’une maladie",F+"etymologie/contagion","nom","contagio"),
 ("11460","fr","contagieux","se communique par contagion",F+"definition/contagieux","adjectif","contagiosus"),
 ("11466","es","contacto","contact",R+"contacto","noun","contactus"),
 ("11470","es","contagio","Acción o efecto",R+"contagio","noun","contagio"),
 ("11471","es","contagioso","contagious",R+"contagioso","adj","contagiosus"),
 ("11478","it","contatto","contact (all senses)",T+"contatto1/","noun","contactus"),
 ("11482","it","contagio","diffusione di una malattia",T+"contagio/","noun","contagio"),
 ("11483","it","contagioso","infectious",T+"contagioso/","adj","contagiosus"),
 ("11486","it","contattare","approccio con qualcuno",T+"contattare/","verb","local_derivation_on_contactus"),
 ("11489","ru","контакт","contact","https://gufo.me/dict/shansky/%D0%BA%D0%BE%D0%BD%D1%82%D0%B0%D0%BA%D1%82","noun","contactus"),
)
IDS={"contactus":"n10722","contagio":"n10724","contagiosus":"n10725","local_derivation_on_contactus":"n10722"}
def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("unexpected ancient dictionary version")
    a={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    wanted=set(IDS.values())|{"n10824","n10825"}
    p={m[1].decode():m[0] for m in E.finditer(ls.read_bytes()) if m[1].decode() in wanted}
    checks={"n10824":"to touch on all sides","n10825":"to wet, moisten","n10722":"1. contingo","n10725":"contagio, II."}
    if any(g not in ascii_space(p[k].decode()) for k,g in checks.items()):
        raise ValueError("substitute neither the other contingo homograph nor a direct suffix")
    o=[]
    for sid,l,h,g,url,pos,history in C:
        i="et11:membership:"+sid ; q=a[i];k=f"stage643:model:tag:{l}:prefix:together:con"
        if (q["word"],q["family"],q["language"],q["authority"])!=(h,"et11:family:tag",l,"exact_confirmed_archive_scope") or g not in q["gloss"] or q["documented_model"] not in (None,k):
            raise ValueError(("native lexical scope mismatch",i))
        # contactus and contagio remain distinct dated intermediate lexemes,
        # not false alternative first-root prefixes.
        paths=[IDS[history],"n10824"]
        if history=="contagiosus":paths.insert(1,"n10724")
        o.append(dict(archive_id=i,word=h,language=l,family=q["family"],lexeme=q["lexeme"],sense=q["sense"],exact_archive_POS=pos,
             stable_model=k,first_component="con-",separately_preserved_intermediate_lineage=history,
             reference=[url,"https://www.treccani.it/vocabolario/contagio/",[LS_URL,[[i,sha256(p[i]).hexdigest()] for i in paths]]],
             decision_reason="Exact recipient history leads to the touching branch of Latin contingere, not its wetting homograph. Later nominal, adjectival or local suffixes do not form another root model.",
             preserved_archive_scope=True,first_component_is_not_terminal_suffix=True,production_changed=False))
    r=dict(new_exact_current_touch_lineage_scopes=len(o),languages=sorted({x["language"] for x in o}),guarded_classical_homograph_not_used="n10825",
            unresolved_modern_verb_or_technical_donor_cases_kept_separate=["contactar","контактировать","контагиозный"],
            production_changed=False,output_sha256=dump(w/"contactus-contagio-shared-first-history.jsonl.gz",o))
    (w/"contactus-contagio-shared-first-history-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

"""Check independently documented Latin scribo prefixes against exact modern readings."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import json
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_scoped_french_readings_with_classical_formations import ascii_space
from verify_english_gcide_first_models import load

M="https://www.merriam-webster.com/dictionary/"
R="https://dle.rae.es/"
C=[
 ("472","en","prescribe","устанавливать правило","p",M+"prescribe","verb"),
 ("483","en","transcription","лингв. транскрипция","t",M+"transcription","noun"),
 ("486","en","inscribe","write or cut","i",M+"inscribe","verb"),
 ("487","en","transcribe","typically speech","t",M+"transcribe","verb"),
 ("497","de","Transkription","phonetischen oder phonologischen","t","https://www.duden.de/rechtschreibung/Transkription","noun"),
 ("509","fr","transcription","лингв. транскрипция","t","https://www.cnrtl.fr/etymologie/transcription","nom"),
 ("520","es","inscripción","inscription","i",R+"inscripci%C3%B3n","noun"),
 ("522","es","prescribir","to prescribe","p",R+"prescribir","verb"),
 ("523","es","transcripción","copiar un texto","t",R+"transcripci%C3%B3n","noun"),
 ("534","it","prescrizione","norma stabilita","p","https://www.treccani.it/vocabolario/prescrizione/","noun"),
 ("549","ru","транскрипция","точная запись звучания","t","https://gramota.ru/spravka/vopros/284054","noun"),
 ("551","ru","транскрибировать","произвести (производить) транскрипцию","t","https://oross.ruslang.ru/orthogr/formula?id=273&page=26","verb"),
]
ROLES={
    "p":("prae-","before:prae","n37924","n37925","write before"),
    "i":("in-","direction:in","n23748","n23750","write in or upon"),
    "t":("trans-","across:trans","n48756","n48758","write over"),
}
def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("incorrect pinned Latin source")
    ar={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    keys={k for _,_,i,j,g in ROLES.values() for k in (i,j)}
    entries={v[1].decode():v[0] for v in E.finditer(ls.read_bytes()) if v[1].decode() in keys}
    proofs={}
    for route,(component,key,verb,noun,meaning) in ROLES.items():
        if meaning not in ascii_space(entries[verb].decode()):raise ValueError("classical independent prefix or function not confirmed")
        proofs[route]=[[p,sha256(entries[p]).hexdigest()] for p in (verb,noun)]
    out=[]
    for id,l,word,witness,route,url,pos in C:
        sc="et11:membership:"+id;a=ar[sc];component,key,*_=ROLES[route]
        authority="prior_owner_working_scope" if id=="534" else "exact_confirmed_archive_scope"
        canon=f"stage643:model:scrib:{l}:prefix:{key}"
        if (a["language"],a["word"],a["family"],a["authority"])!=(l,word,"et11:family:scrib",authority) or witness not in a["gloss"] or a["documented_model"] not in (None,canon):
            raise ValueError(("exact identified archived meaning changed",sc))
        refs=[url,[LS_URL,proofs[route]]]
        if id=="509":refs.append("https://www.cnrtl.fr/etymologie/transcrire")
        out.append(dict(archive_id=sc,word=word,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
           first_component=component,stable_model=canon,reference=refs,exact_archive_POS=pos,
           confirmed_archive_authority_preserved=authority,pure_word_form_not_counted=True,
           decision_reason="The exact receiving-language reading uses a documented Latin scribo branch; its independent directional or temporal prefix predates the recipient word's later suffixes.",
           membership_unchanged=True,production_changed=False))
    rec=dict(exact_current_scopes=len(out),preserved_prior_owner_work_scope=1,
             unconfirmed_similar_shape_not_admitted=["English constructed-script conscript","Italian participial prescritto"],
             production_changed=False,output_sha256=dump(w/"scrib-explicit-prefix-recipient-histories.jsonl.gz",out))
    (w/"scrib-explicit-prefix-recipient-histories-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

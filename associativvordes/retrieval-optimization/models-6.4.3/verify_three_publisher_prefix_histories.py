"""Bind exact documented prefix senses without confusing classical homographs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_scoped_french_readings_with_classical_formations import ascii_space
from verify_english_gcide_first_models import load

def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("wrong classical lexicon")
    active={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    rows={q["archive_id"]:q for q in load(w,"prefix-current-archive-review-witnesses62","output_sha256")}
    latin={}
    for r in E.finditer(ls.read_bytes()):
        k=r[1].decode()
        if k in {"n23410","n23411","n9540"}:
            latin[k]=(ascii_space(r[0].decode()),sha256(r[0]).hexdigest())
    if "uninhabitable" not in latin["n23410"][0] or "inhabito" not in latin["n23411"][0] or "fellow-suffering" not in latin["n9540"][0]:
        raise ValueError("named independent classical readings no longer available")
    specs=(
        ("5263","fr","habit","inhabitable","uninhabitable","in-","negative:in",[
          "https://www.cnrtl.fr/definition/inhabitable","https://logeion.org/inhabitabilis",LS_URL,
          ["negative_donor","n23410",latin["n23410"][1]],["positive_other_lexeme_not_inherited","n23411",latin["n23411"][1]]],
          "The French article selects the negative Latin homograph; the similarly written positive form based on inhabito cannot be used for this reading."),
        ("1587","fr","ag","réaction","reaction (action in response to an event)","re-","back:re",[
          "https://www.cnrtl.fr/etymologie/r%C3%A9action"],
          "The archived response meaning is explicitly attested; the Scholastic Latin donor reactio is formed with independent re- on actio."),
        ("8625","it","pat","compassione","sentimento di sofferta partecipazione al male altrui","con-","together:con",[
          "https://www.treccani.it/vocabolario/compassione/","https://www.treccani.it/vocabolario/compatire/",
          [LS_URL,"n9540",latin["n9540"][1]]],
          "Treccani explicitly traces late Latin compassio through compati, independent con- plus pati. The Greek translation model does not replace the recorded Latin derivation."),
    )
    out=[]
    for id,l,f,word,gloss,piece,role,ref,why in specs:
        i="et11:membership:"+id;a=active[i]; b=rows[i]
        model=f"stage643:model:{f}:{l}:prefix:{role}"
        if b["word"]!=word or (a["word"],a["family"],a["language"],a["authority"],a["gloss"])!=(word,"et11:family:"+f,l,"exact_confirmed_archive_scope",gloss) or a["documented_model"] not in (None,model):
            raise ValueError("specified exact archived reading shifted")
        out.append(dict(archive_id=i,family=a["family"],word=word,language=l,lexeme=a["lexeme"],sense=a["sense"],
            first_component=piece,stable_model=model,reference=ref,decision_reason=why,
            membership_unchanged=True,production_changed=False))
    r=dict(exact_new_prefix_paths=len(out),latin_contrary_meaning_other_lexeme_not_hidden=True,production_changed=False,
        output_sha256=dump(w/"three-publisher-prefix-history-proofs.jsonl.gz",out))
    (w/"three-publisher-prefix-history-proofs-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

"""Keep the same named concedere lineage together across verified current readings."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_scoped_french_readings_with_classical_formations import ascii_space
from verify_english_gcide_first_models import load

C=(
("2450","en","concede","To yield","https://www.merriam-webster.com/dictionary/concede","verb"),
("2451","en","concession","The act of conceding","https://www.merriam-webster.com/dictionary/concession","noun"),
("2469","de","Konzession","Zugeständnis","https://www.duden.de/rechtschreibung/Konzession","noun"),
("2479","fr","concéder","Accorder, octroyer un privilège","https://www.cnrtl.fr/etymologie/conc%C3%A9der","verbe"),
("2480","fr","concession","Action de concéder","https://www.cnrtl.fr/etymologie/concession","nom"),
("2497","es","conceder","to grant, to concede","https://dle.rae.es/conceder","verb"),
("2498","es","concesión","concession","https://dle.rae.es/concesi%C3%B3n","noun"),
("2515","it","concedere","offrire qualcosa","https://www.treccani.it/vocabolario/concedere/","verb"),
("2516","it","concessione","conferimento di una situazione vantaggiosa","https://www.treccani.it/vocabolario/concessione/","noun"),
)
def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("incorrect fixed classical edition")
    anchored={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    p={m[1].decode():m[0] for m in E.finditer(ls.read_bytes()) if m[1] in (b"n9766",b"n9793")}
    if "a strengthened cedo" not in ascii_space(p["n9766"].decode()) or "granting" not in ascii_space(p["n9793"].decode()):
        raise ValueError("historical morphology not recovered from exact locus")
    output=[]
    for raw,l,word,gl,url,pos in C:
        i="et11:membership:"+raw
        a=anchored[i]
        key=f"stage643:model:ced:{l}:prefix:intensive:con"
        old=f"stage643:model:ced:{l}:prefix:together:con" if raw=="2515" else None
        if (a["language"],a["word"],a["family"],a["authority"])!=(l,word,"et11:family:ced","exact_confirmed_archive_scope") or gl not in a["gloss"] or a["documented_model"] not in {old,key}:
            raise ValueError(("exact branch does not match",word,i))
        output.append(dict(archive_id=i,word=word,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS=pos,
            first_component="con-",stable_model=key,prior_unsupported_semantic_key_to_reconcile=old,
            reference=[url,[LS_URL,[[k,sha256(x).hexdigest()] for k,x in sorted(p.items())]]],
            decision_reason="The exact current grant/yield reading names the same Latin lineage. Lewis & Short explicitly analyzes concēdo as strengthened cēdo, not an independent native together-forming event.",
            preserve_existing_scoped_lexical_F=True,preserve_lexeme_and_membership=True,production_changed=False))
    r=dict(confirmed_scoped_readings=len(output),metadata_key_corrections=sum(a["prior_unsupported_semantic_key_to_reconcile"] is not None for a in output),
           original_corpus_evidence_preserved=True,production_changed=False,output_sha256=dump(w/"verified-concedere-classical-prefix-roles.jsonl.gz",output))
    (w/"verified-concedere-classical-prefix-roles-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis)

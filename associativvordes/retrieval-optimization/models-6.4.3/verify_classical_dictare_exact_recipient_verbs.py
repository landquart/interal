"""Bind exact dictare-branch verbs; the historical dictatus noun is distinct."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from lxml import etree as X
from audit_gaffiot_1934_exact_absent_donors import PIN as GAFFIOT_PIN,SRC as GAFFIOT
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

CASES={
 "3648":("en","dictate","To speak in order for someone to write down the words.","https://www.merriam-webster.com/dictionary/dictate"),
 "3685":("fr","dicter","диктовать, надиктовывать (текст)","https://www.cnrtl.fr/etymologie/dicter"),
 "3705":("es","dictar","to pronounce","https://dle.rae.es/dictar"),
 "3729":("it","dettare","dire parola con lentezza","https://www.treccani.it/vocabolario/dettare/"),
}
def run(w,gaffiot,lewis,member):
    if (digest(gaffiot),digest(lewis),digest(member))!=(GAFFIOT_PIN,LS_PIN,MEMBER_LOCK):
        raise ValueError("the original inputs are not the pinned published releases")
    doc=X.parse(str(gaffiot),X.XMLParser(resolve_entities=False,no_network=True))
    ix={r.sourceline:r for r in doc.findall("./text/body/div0/entryFree") if r.sourceline in {49994,49996}}
    if not ("part. de" in "".join(ix[49994].itertext()) and "dicto."==ix[49994].findtext("latin") and ix[49996].find("gen") is not None):
        raise ValueError("exact distinct Latin forms not reproduced")
    ls={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in {b"n13804",b"n13823"}}
    if b"<pos>v. freq. a.</pos> <etym>2. dico</etym>" not in ls["n13823"] or latin(H.search(ls["n13804"])[1].decode())!="dico":
        raise ValueError("independently attested Latin frequentative changed")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    out=[]
    with sql(member) as con:
     for n,(l,word,g,publisher) in CASES.items():
        i="et11:membership:"+n;y=x[i]
        p,state=con.execute("select pos,archive_status from archive_evidence where id=?",(n,)).fetchone()
        m=f"stage643:model:dic:{l}:latin-pivot:dicto"
        if (y["language"],y["word"],y["family"],y["gloss"],p,state)!=(l,word,"et11:family:dic",g,"verb","confirmed") or y["role"]=="base" or y["documented_model"] not in (None,m) or y["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or y.get("owner_derivative_rank_exclusion"):
            raise ValueError(("archived recipient scope or normative boundary differs",i))
        ref=[publisher,[LS_URL,[[i,sha256(z).hexdigest()] for i,z in sorted(ls.items())]]]
        if l=="en":
            a=h[i]
            if a["archived_pos"]!="verb" or a["latin_mention_sequence"][0]["key"]!="dictatus":
                raise ValueError("English evidence does not identify the frozen verb")
            ref.extend([[GAFFIOT,49994,sha256(X.tostring(ix[49994],encoding="UTF-8",with_tail=False)).hexdigest()],
                        ["pinned_exact_native_scope",a["native_locus"]]])
        why="The exact modern verb is documented by its own editor. The independently published Classical Latin frequentative dictare from the verb 'to say' is earlier than the inflectional participle; neither the differently labelled Latin dictatus noun nor a modern same-spelling noun supplies the model or its frequency."
        out.append(dict(archive_id=i,language=l,word=word,family=y["family"],lexeme=y["lexeme"],sense=y["sense"],exact_archive_POS="verb",
            first_component="-t-:frequentative",stable_model=m,decision_reason=why,reference=ref,
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="classical-dictare-exact-recipient-verbs"
    p=dict(exact_verb_scopes=len(out),selected_first_lexical_origin="dictare/frequentative of dicere",
      homographic_ancient_and_modern_nouns_not_reclassified=True,
      production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","gaffiot","lewis","member"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.gaffiot,z.lewis,z.member)

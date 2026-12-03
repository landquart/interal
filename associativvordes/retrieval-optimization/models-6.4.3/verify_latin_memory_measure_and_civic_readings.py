"""Attest distinct contemporary senses using pinned earlier formation paths."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="latin-memory-measure-and-civic-exact-readings"
AH="https://www.ahdictionary.com/word/search.html?q="
CASES={
 "6941":("memor","en","memorable","adj","Worthy to be remembered; very important or remarkable.",0,("n28601","n28619"),
          "-are:denominal_verb","latin-pivot:memoro",
          ("en-memorable.html","e186f6255be6434007ee0b8752c209262f96eb86b4a334979b0e032c91010fa6",AH+"memorable",
           ("Worth being remembered or noted","from Latin memorābilis","from memorāre","from memor")),
          None,"English memorable is a borrowing via Latin memorabilis from the earlier lexical verb memorare, to bring to mind, from memor. The English surface split memory + -able cannot replace the earlier formation."),
 "6992":("mer","en","mensuration","noun","The act or process of measuring; measurement.",0,("n28714","n28717","n28711","n28947"),
          "-ura:deverbal_action_noun","latin-pivot:mensura",
          ("en-mensuration.html","8bdcffbaca72c9ae046a947b7bb9ce6b398458ed56dd2e28f135b0e90a3c81dc",AH+"mensuration",
           ("act, process, or art of measuring","mēnsūrātiō","from Latin mēnsūra")),
          ("en-measure.html","2f05b015689f9d20eeaee17a2df445c5ad4b8a0bef253aa9f3a9a0cfb8cbb8d2",AH+"measure",
           ("from Latin mēnsūra, from mēnsus","past participle of mētīrī")),
          "The general process of measuring continues mensuratio via mensuro and the earlier action noun mensura. The metior participial stem mens- is not a separate first lexical model."),
 "6005":("liber","en","liberation","noun","The achievement of equal rights and status, particularly as seen as freedom from historic and structural oppression.",2,("n26474","n26479"),
          "-are:denominal_verb","latin-pivot:libero",
          ("en-liberation.html","c84249d910f6bff379b77c606d003a7469522ccae22fb90058065284227f449c",AH+"liberation",
           ("trying to achieve equal rights and status",)),
          ("en-liberate.html","faea0350edf3446c73f30ca4c01c39ccbbe7f59b6637ac2da018b2f9771960ac",AH+"liberate",
           ("from oppression","līberāre","from līber, free")),
          "The social equality sense is independently attested in the current article, separate from generic release. Its Latin nominal source liberatio continues the free-making verb liberare; later social meaning does not prove a separate first formation."),
 "1289":("fac","fr","pacification","noun","pacification",0,("n33302","n33306"),
          "paci-:lexical_compound","latin-pivot:pacifico",
          ("fr-pacification.html","9aed1d65438a2438fd9071ef15cf23665371f06291d94f4788f330a62fb74e47",
           "https://www.cnrtl.fr/definition/pacification",("retour à la paix","pacificatio","pacifier")),
          ("it-pacificare.html","044ae48d61e841c232e7d4599f1d9f8776f686abbf5020d4b334d2f64ad68b07",
           "https://www.treccani.it/vocabolario/pacificare/",("comp. di pax pacis","tema di facĕre")),
          "The exact French lexical noun continues Latin pacificatio from the peace-making compound pacifico. Relative to fac, the first lexical constituent paci- is distinct from later nominalization."),
}
def run(w,native,lewis,editors):
    ids={"et11:membership:"+i for i in CASES}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("formation proof limited to development")
    archive={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    native_rows={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    if digest(lewis)!=LS_PIN:raise ValueError("wrong Latin edition")
    loci={x for r in CASES.values() for x in r[6]}
    lat={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode() in loci}
    if set(lat)!=loci:raise ValueError("missing exact original Latin entry")
    out=[]
    for i,(family,language,word,pos,gloss,slot,nodes,component,tail,pub,extra,reason) in CASES.items():
        key="et11:membership:"+i; a,r=native_rows[key],archive[key]
        authority="prior_owner_working_scope" if i=="6992" else "exact_confirmed_archive_scope"
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(f"et11:family:{family}",language,word,gloss,authority) or r["role"]=="base" or r.get("owner"):
            raise ValueError(("different already admitted reading",i))
        if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(word,r["lexeme"],r["sense"],pos,slot):
            raise ValueError("original lexical scope not found")
        if tuple(z["entry"] for z in a["classical_chain"])!=nodes or any(sha256(lat[z["entry"]]).hexdigest()!=z["byte_sha256"] or
             latin(H.search(lat[z["entry"]])[1].decode())!=latin(z["word"]) for z in a["classical_chain"]):
            raise ValueError("the independently attested classical chain changed")
        mod=f"stage643:model:{family}:{language}:{tail}"
        if r["documented_model"] not in (None,mod):raise ValueError("different prior first model")
        refs=[editorial(*pub,editors),a["native_locus"],*[[LS_URL,z["entry"],z["byte_sha256"]] for z in a["classical_chain"]]]
        if extra:refs.append(editorial(*extra,editors))
        out.append(dict(archive_id=key,language=language,family=r["family"],word=word,lexeme=r["lexeme"],sense=r["sense"],
           first_component=component,stable_model=mod,reference=refs,decision_reason=reason,
           no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native","lewis","editors"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.lewis,a.editors)

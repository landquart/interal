"""Verify the body-size noun and the emblem reading, not mere spelling families."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="italian-corpulenza-insignia-exact-readings"
CASES={
 "3067":("corp","corpulenza","stoutness, corpulence",0,("n11266","n11267","n11268"),
     "-ulent-:abundance_adjective","latin-pivot:corpulentus",
     "af028a30f90f8e3811ee101c1a961766a6675fda20f3139aa825b5d0a815ff29",
     ("corpulentia","grosse dimensioni del corpo o del ventre"),
     "The body size noun continues corpulentia, through corpulentus explicitly derived from corpus. The later abstract-noun ending is not the first formation."),
 "10691":("sign","insegna","insignia (plural)",1,("n23841","n23845"),
     "in-","latin-pivot:insignis",
     "70a831761e45b0ae007a7e8d5ef7b44fe75a3f81bfc00bfe35c430ef7258b9e9",
     ("insĭgnia","pl. del sost. neutro insigne","signum","le i. della Legion d’Onore"),
     "The plural insignia referring to marks of dignity continues classical insignia from insigne and insignis, with in- before signum. The distinct modern shop-sign slot remains outside this proof."),
}

def run(w,native,lewis,editors):
    ids={"et11:membership:"+i for i in CASES}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("formation proof limited to development")
    archive={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    native_rows={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    if digest(lewis)!=LS_PIN:raise ValueError("wrong Latin edition")
    loci={x for r in CASES.values() for x in r[4]}
    lat={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode() in loci}
    if set(lat)!=loci or b"<etym>corpus</etym>" not in lat["n11267"] or b"<etym>in-signum</etym>" not in lat["n23845"]:
        raise ValueError("first formation disconnected from original root")
    parent=editorial("it-corpulento.html","df196462bcd3c132908c896bd05c44cc666ea26feac5949c411d4452bb7c23c1",
      "https://www.treccani.it/vocabolario/corpulento/",("corpulentus","corpus"),editors)
    out=[]
    for i,(family,word,gloss,slot,nodes,component,tail,pin,cues,reason) in CASES.items():
        key="et11:membership:"+i; a,r=native_rows[key],archive[key]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(f"et11:family:{family}","it",word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError("different already admitted reading")
        if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(word,r["lexeme"],r["sense"],"noun",slot):
            raise ValueError("exact original noun scope not found")
        if tuple(z["entry"] for z in a["classical_chain"])!=nodes or any(sha256(lat[z["entry"]]).hexdigest()!=z["byte_sha256"] or
             latin(H.search(lat[z["entry"]])[1].decode())!=latin(z["word"]) for z in a["classical_chain"]):
            raise ValueError("the independently attested classical chain changed")
        mod=f"stage643:model:{family}:it:{tail}"
        if r["documented_model"] not in (None,mod):raise ValueError("different prior first model")
        modern=editorial("it-"+word+".html",pin,"https://www.treccani.it/vocabolario/"+word+"/",cues,editors)
        refs=[modern,a["native_locus"],*[[LS_URL,z["entry"],z["byte_sha256"]] for z in a["classical_chain"]]]
        if family=="corp":refs.append(parent)
        out.append(dict(archive_id=key,language="it",family=r["family"],word=word,lexeme=r["lexeme"],sense=r["sense"],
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

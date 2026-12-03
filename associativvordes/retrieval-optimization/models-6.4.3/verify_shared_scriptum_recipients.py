"""Attest two exact scriptum descendants and keep Schrift on a distinct branch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="scriptum-shared-nominal-branches"
ED={
 "477":("en","script","A writing; a written document.", [
   ("script-ah.html","5343b573c62135c2bf10476501af352ec3f3ca53bf59750e6973a8ffc521cd01",
    "https://ahdictionary.com/word/search.html?q=SCRIPT",("a piece of writing","from Old French escrit","from Latin scrīptum","from neuter past participle")),
   ("script-ox.html","6e3e9481fe7195404131ef8b6fcf4effe4948cf3d6e588d6fe5ef23763a6b3d0",
    "https://www.oxfordlearnersdictionaries.com/us/definition/english/script_1",("in the sense ‘something written’","neuter past participle (used as a noun)"))]),
 "499":("de","Skript","script, notes, transcript (a writing or written document, particularly of a topic dealt with in university)", [
   ("skript-duden.html","1ff00b86ec507ac29fe6ed398ac6d350e894a23669d707ee4c53893c89666175",
    "https://www.duden.de/rechtschreibung/Skript",("Nachschrift einer Vorlesung","englisch script < altfranzösisch escript < lateinisch scriptum","2. Partizip von: scribere"))]),
}
CONTRAST=("schrift-dwds.html","1397097d8621390523b26ac500c074f34dc501df912e231d19d61a2c13a5642e","https://www.dwds.de/wb/Schrift",
          ("Abstraktbildungen mit t-Suffix","unter dem Einfluß von lat. scrīptum","germ. Bildungsweise und Lehnwortbeziehungen"))

def run(w,native,source,ed):
    if digest(source)!=LS_PIN:raise ValueError("unapproved Latin edition")
    ids={"et11:membership:"+i for i in [*ED,"498"]}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:raise ValueError("not exclusively development")
    arc={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    nat={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    loci={b"n43107":"scriptum",b"n43092":"scribo"}
    raw={m[1]:m[0] for m in E.finditer(source.read_bytes()) if m[1] in loci}
    if {k:latin(H.search(v)[1].decode()) for k,v in raw.items()}!=loci or b"scribo" not in raw[b"n43107"]:
        raise ValueError("Latin lemma or redirect changed")
    common=[LS_URL,[[k.decode(),sha256(v).hexdigest()] for k,v in sorted(raw.items())]]
    contrast=editorial(*CONTRAST,ed)
    negative=arc["et11:membership:498"]
    if (negative["word"],negative["gloss"])!=("Schrift","writing, script") or (negative["documented_model"] or "").endswith("scriptum-nominalization"):
        raise ValueError("shared donor incorrectly assigned to German internal abstraction")
    out=[]
    for i,(l,word,gloss,refs) in ED.items():
        key="et11:membership:"+i; a,r=nat[key],arc[key]
        pivot,=a["classical_chain"]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:scrib",l,word,gloss,"exact_confirmed_archive_scope") or r["role"]=="base" or r.get("owner"):
            raise ValueError("exact archived recipient changed")
        if (a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2],pivot["entry"],pivot["byte_sha256"])!=(
              r["lexeme"],r["sense"],"noun",0,"n43107",sha256(raw[b"n43107"]).hexdigest()):
            raise ValueError("exact native recipient or Latin identity changed")
        model=f"stage643:model:scrib:{l}:latin-pivot:scriptum-nominalization"
        if r["documented_model"] not in (None,model):raise ValueError("cannot displace documented model")
        out.append(dict(archive_id=key,language=l,word=word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component="scriptum_nominalization",stable_model=model,
           reference=[*[editorial(*b,ed) for b in refs],a["native_locus"],common],
           decision_reason="The exactly scoped English written document and German lecture transcript continue the lexical Latin noun scriptum along separately attested borrowing paths. German Schrift is a Germanic t-suffix formation influenced by scriptum and cannot inherit this single formation proof.",
           no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        open_contrast=dict(scope=negative["scope"],reference=contrast,status="germanic_t_formation_under_latin_influence_not_same_route"),
        production_changed=False,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser()
    for arg in ("work","native","source","editors"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native,a.source,a.editors)

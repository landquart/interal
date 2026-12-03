"""Recognize independent lexicalized agenda nouns, not a universal gerundive derivative."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from lxml import html
import json
from audit_mlw_bookmarked_exact_donors import ED,ROOT,PUB
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

CASES={
 "1550":("en","A temporally organized plan for matters to be attended to.","https://www.merriam-webster.com/dictionary/agenda"),
 "1616":("es","Libro en blanco para anotar actividades personales previstas.","https://dle.rae.es/agenda"),
 "1640":("it","taccuino dove scrivere appuntamenti, indirizzi e numeri di telefono","https://www.treccani.it/vocabolario/agenda/"),
}
ITPIN="39be1d2e57583210344504401976da0e4bc8a83ca92612393abd365f9a794f41"
def run(w,pdf,member,lewis,treccani):
    import fitz
    if (digest(pdf),digest(member),digest(lewis),digest(treccani))!=(ED["01"][1],MEMBER_LOCK,LS_PIN,ITPIN):
        raise ValueError("original approved source provenance drifted")
    with fitz.open(pdf) as d:
        page=" ".join(d[200].get_text().split())
        if "4. agendum, -i n." not in page or "3. agenda, -ae" not in page:raise ValueError("medieval nominal entries not independently discernible")
    it=" ".join(html.fromstring(treccani.read_bytes()).text_content().split())
    if "gerundivo neutro pl. di agĕre" not in it or "Taccuino con pagine datate" not in it:
        raise ValueError("independent exact Italian recipient noun not reproduced")
    ago,=[m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n1605"]
    if latin(H.search(ago)[1].decode())!="ago":raise ValueError("classical base lemma changed")
    scopes=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    examples={r["language"]:r["documented_model"].split(":",4)[-1] for r in scopes.values()
              if r["word"].casefold()=="agenda" and r["family"]=="et11:family:ag" and r["documented_model"]}
    if examples.get("de")!="latin-pivot:agenda" or examples.get("fr")!="latin-pivot:agenda":
        raise ValueError("previous independently retained shared model is not attested")
    out=[]
    with sql(member) as m:
      for n,(l,gloss,ref) in CASES.items():
        i="et11:membership:"+n;x=scopes[i];k=f"stage643:model:ag:{l}:latin-pivot:agenda"
        gram,status=m.execute("select pos,archive_status from archive_evidence where id=?",(n,)).fetchone()
        if (x["word"],x["language"],x["family"],x["gloss"],gram,status)!=("agenda",l,"et11:family:ag",gloss,"noun","confirmed"):
            raise ValueError(("would cross exact scoped archived lexical identity",i))
        if x["documented_model"] not in (None,k) or x["role"]=="base" or x["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or x.get("owner_derivative_rank_exclusion"):
            raise ValueError(("existing normative limit would change",i))
        rs=[[PUB,ROOT+ED["01"][0]+"#page=201",ED["01"][1],sha256(page.encode()).hexdigest()],
            ref,[LS_URL,"n1605",sha256(ago).hexdigest()],["pinned_archive_scope_and_head",i,x["lexeme"],x["sense"]]]
        if l=="en":rs.append("https://www.merriam-webster.com/dictionary/agendum")
        if l=="it":rs.append(["pinned_recipient_editor",ITPIN])
        why="The modern editor records the exact independent noun, historically from the nominalized neuter plural of agere. The medieval article independently distinguishes the gerundival form, the mass-service feminine noun and the plural nominal reality. Only the already attested shared agenda noun model is applied; the bare inflection and the ecclesiastical reading are not reassigned."
        out.append(dict(archive_id=i,word="agenda",language=l,family=x["family"],lexeme=x["lexeme"],sense=x["sense"],
          stable_model=k,first_component="-nd-:lexicalized_gerundive",exact_archive_POS="noun",decision_reason=why,reference=rs,
          membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="mlw-agenda-exact-lexical-noun-branches"
    p=dict(exact_current_noun_scopes=len(out),historical_distinct_service_or_inflection_forms_not_promoted=True,
       other_existing_lexical_lanes_unchanged=True,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","pdf","member","lewis","treccani"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.pdf,a.member,a.lewis,a.treccani)

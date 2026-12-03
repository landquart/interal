"""Prove the exact Latin compound in three independently attested recipient verbs."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
PIN="f96ce3b5ec93b24fca9d30740d371408bf97774f4ac813aa27557f58cda9fa81"
PUB="https://glossaria.eu/ngml/ngml-sources/"
PDF="https://glossaria.eu/sources/ngml/02_NGML_Ma.pdf"
CASES={
 "11768":("en","maintain","https://www.merriam-webster.com/dictionary/maintain"),
 "11813":("es","mantener","https://dle.rae.es/mantener"),
 "11831":("it","mantenere","https://www.treccani.it/vocabolario/mantenere/"),
}
def run(w,pdf,lewis):
    import fitz
    if (digest(pdf),digest(lewis))!=(PIN,LS_PIN):raise ValueError("wrong pinned original historical volumes")
    with fitz.open(pdf) as d:
        a=" ".join(d[98].get_text().split())
        if "manuteneo 2. trans. [manus et teneo]" not in a or "maintenir, défendre, protéger" not in a:
            raise ValueError("earliest compound editorial role not independently attested")
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    src=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    book={}
    for m in E.finditer(lewis.read_bytes()):
        z=H.search(m[0])
        if z and latin(z[1].decode()) in {"manus","teneo"}:book[m[1].decode()]=[m[1].decode(),sha256(m[0]).hexdigest()]
    if len(book)<2:raise ValueError("loss of classical lexical input attestation")
    out=[]
    for n,(l,word,publisher) in CASES.items():
        i="et11:membership:"+n;r=x[i];h=src[i];model=f"stage643:model:ten:{l}:latin-pivot:manuteneo"
        if (r["language"],r["word"],r["family"],h["archived_pos"],h["latin_mention_sequence"][0]["key"])!=(l,word,"et11:family:ten","verb","manuteneo"):
            raise ValueError("current publisher or lexeme scope changed")
        if r["documented_model"] not in (None,model) or r["authority"] not in {"prior_owner_working_scope","exact_confirmed_archive_scope"} or r["role"]=="base" or r.get("owner_derivative_rank_exclusion"):
            raise ValueError("the archived member authority changed")
        why="The medieval source separates the independent preposed lexical element manu from the holding verb teneo and explicitly records the continued holding/protection route. The modern exact editorial origins agree; the ablative is not a generic prefix and modern frequency is not shared."
        ref=[[PUB,PDF+"#page=99",PIN,sha256(a.encode()).hexdigest()],[LS_URL,*book.values()],publisher,["pinned_exact_native_scope",h["native_locus"]]]
        out.append(dict(archive_id=i,word=word,language=l,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],exact_archive_POS="verb",
            first_component="manu-:lexical_compound",stable_model=model,decision_reason=why,reference=ref,
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
    n="ngml-exact-manutenere-recipient-branches"
    p=dict(exact_archival_scopes=len(out),family="ten",one_original_compound_three_independent_recipient_readings=True,
        printed_corpus_context_not_redistributed=True,production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","pdf","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.pdf,a.lewis)

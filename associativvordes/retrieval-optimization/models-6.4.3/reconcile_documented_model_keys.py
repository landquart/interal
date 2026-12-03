"""Bind reviewed component-only rows to scoped canonical keys, fail closed on unknown eligibility."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql

# Each entry reopens its exact rooted history, not generic spelling-to-key rules.
RULES={
 "10788":("soliste","sol","fr","-iste","native-suffix:musician-agent:-iste","https://www.cnrtl.fr/etymologie/soliste","Direct solo + musician-agent -iste."),
 "2559":("incertain","cert","fr","in-","prefix:negative:in","https://www.cnrtl.fr/etymologie/incertain","Independent negative prefix over the attested certain adjective."),
 "3327":("curate","cur","en","curatus_nominalization","latin-pivot:curatus-nominalization","https://www.merriam-webster.com/dictionary/curate","The assistant-priest noun is the historical substantivized cūrātus, not the separate content-curation verb."),
 "4279":("reflex","flex","en","re-","prefix:back:re","https://www.merriam-webster.com/dictionary/reflex","The exact backward-turned adjective continues reflectere/reflexus, with independent re-; the reflex action noun is not allocated."),
 "7001":("mesurable","mer","fr","-able","native-suffix:capacity:-able","https://www.cnrtl.fr/definition/mesurable","Relative to the already documented national measuring verb mesurer, the exact adjective adds -able."),
 "7005":("mesurage","mer","fr","-age","native-suffix:action:-age","https://www.cnrtl.fr/definition/mesurage","Relative to the already documented national measuring verb, the action noun adds -age."),
 "7015":("misurabile","mer","it","-abile","native-suffix:capacity:-abile","https://www.treccani.it/vocabolario/misurabile/","Treccani explicitly derives the exact adjective from misurare, with Latin cited as comparison."),
 "8323":("nombreux","numer","fr","-eux","native-suffix:abundance:-eux","https://www.cnrtl.fr/etymologie/nombreux","TLFi explicitly derives the French adjective from nombre, with Latin numerosus a comparison, not the route.")
}
READY={"exact_confirmed_archive_scope","prior_owner_working_scope"}
def run(w,base):
    if digest(base)!=BASE_LOCK:raise ValueError("archive source changed")
    q=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=q["scope_sha256"]:raise ValueError("scope snapshot changed")
    docs={r["scope"].split(":")[-1]:r for r in map(json.loads,a.splitlines()) if r["documented_first_component"]}
    out=[]
    with sql(base) as db:
        for id,(word,f,l,comp,key,ref,why) in sorted(RULES.items()):
            row=docs[id]; model=f"stage643:model:{f}:{l}:{key}"
            typ=db.execute("SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{f}",)).fetchone()
            if typ!=("root",) or (row["word"],row["family"],row["language"],row["documented_first_component"])!=(word,f"et11:family:{f}",l,comp) or row["role"] not in {"member","representative"} or row["authority"] not in READY or row["documented_model"] not in (None,model):
                raise ValueError("canonical reconciliation lacks an exact documentary and admissible scope")
            evidence=[x["lane"] for x in row["evidence_locators"] if x["component"]==comp and not x["stable_model"]]
            if not evidence:raise ValueError("reviewed original component evidence missing")
            out.append(dict(archive_id=row["scope"],family=row["family"],word=word,language=l,lexeme=row["lexeme"],sense=row["sense"],
                 first_component=comp,stable_model=model,reference=ref,decision_reason=why,
                 reviewed_component_source_lanes=evidence,prior_authority_preserved=row["authority"],
                 source_frequency_changed=False,model_pool_closed=False,production_changed=False))
    unresolved=[r for r in docs.values() if not r["documented_model"] and r["scope"].split(":")[-1] not in RULES]
    r=dict(baseline_documentary_component_only_scopes=len(out)+len(unresolved),
           reconciled_model_scope_keys=len(out),still_held=[dict(scope=x["scope"],word=x["word"],eligibility=x["authority"]) for x in unresolved],
           preserves_owner_working_scopes=True,selected_representatives=0,
           output_sha256=dump(w/"reconciled-documentary-model-keys.jsonl.gz",out),production_changed=False)
    (w/"reconciled-documentary-model-keys-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base)

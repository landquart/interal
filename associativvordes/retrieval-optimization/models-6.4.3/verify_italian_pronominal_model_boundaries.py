"""Distinguish pronominal lexical derivatives from mere attached pronouns."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump
 
IT={
 "11824":("astenersi","https://www.treccani.it/vocabolario/astenere/",
     "The established Italian pronominal verb continues Latin abstinere (abs- + tenere). The terminal si is pronominal and not a significant derivational model component."),
 "11825":("astensione","https://www.treccani.it/vocabolario/astensione/",
     "The action noun comes through French abstention from late Latin abstentio, derived from abstinere. Its first independent model component is still the earlier abs-, not the later noun suffix."),
}
def run(work):
    a=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    z=gzip.decompress((work/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(z).hexdigest()!=a["scope_sha256"]:raise ValueError("changed archival reading map")
    rows={x["scope"]:x for s in z.splitlines() if (x:=json.loads(s))["language"]=="it"}
    out=[]
    for k,(word,source,why) in IT.items():
        q=rows["et11:membership:"+k]
        if (q["word"],q["family"],q["authority"])!=(word,"et11:family:ten","exact_confirmed_archive_scope"):
            raise ValueError("targeted pronominal/archive scope changed")
        out.append(dict(archive_id=q["scope"],word=word,family=q["family"],language="it",
             lexeme=q["lexeme"],sense=q["sense"],first_component="abs-",
             stable_model="stage643:model:ten:it:prefix:distance:abs",
             reference=source,decision_reason=why,new_membership=False,removed_member=False,final_representative=None))
    h=dict(exact_inherited_model_scopes=len(out),family_retained=True,enclitic_is_substantive_model=None,
      same_prefixed_historical_model=len({x["stable_model"] for x in out})==1,
      unbound_homograph_preserved={"word":"referenziale","dictionary":"https://www.treccani.it/vocabolario/referenziale/",
                                 "reason":"A separate documented adjective, not eliminated by the Morph-it homographic verbal string."},
      output_sha256=dump(work/"reviewed-italian-pronominal-models.jsonl.gz",out),production_changed=False)
    (work/"reviewed-italian-pronominal-models-receipt.json").write_text(json.dumps(h,indent=2,sort_keys=True)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

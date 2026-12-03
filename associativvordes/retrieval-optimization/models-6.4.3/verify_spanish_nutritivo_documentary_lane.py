"""Bind the independent DiCCA-XV historical evidence for modern Spanish nutritivo."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump

HISTORICAL="https://stel.ub.edu/diccaxv/listings/NeologismsIndex/page%3A232/myLanguage%3Aes"
RAE="https://dle.rae.es/nutritivo"
def run(w):
    r=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    b=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=r["scope_sha256"]:raise ValueError("changed archive scopes")
    roles={x["scope"]:x for x in map(json.loads,b.splitlines()) if x["scope"] in {"et11:membership:8376","et11:membership:8377"}}
    a,c=[roles[f"et11:membership:{i}"] for i in ("8376","8377")]
    if (a["family"],a["language"],a["word"],a["authority"],a["gloss"])!=("et11:family:nutr","es","nutritivo","exact_confirmed_archive_scope","Capaz de nutrir.") or (c["family"],c["language"],c["word"],c["role"],c["authority"])!=(a["family"],"es","nutrir","base","exact_confirmed_archive_scope"):
        raise ValueError("new documentation does not bind the original lexical entries")
    model="stage643:model:nutr:es:native-suffix:capacity:-ivo"
    if a["documented_model"] not in (None,model):raise ValueError("conflicting first model")
    q=dict(archive_id=a["scope"],family=a["family"],word=a["word"],language=a["language"],lexeme=a["lexeme"],sense=a["sense"],
        first_component="-ivo",stable_model=model,reference=[HISTORICAL,RAE],
        decision_reason="DiCCA-XV explicitly derives the exact Spanish lexical adjective from nutrir and distinguishes it from separately borrowed nutrimento. The i/t of the attested derivative stem does not establish a prior independent Spanish lexical formation. The review does not deny the existence of the parallel learned Latinate form.",
        earliest_attested_in_DiCCA_XV=1494,
        cited_earlier_corpus_range=[1381,1418],
        raw_scope_base=c["scope"],normalized_function="capacity",not_a_sense_frequency=True,production_changed=False)
    rec=dict(proven_scopes=1,new_normative_memberships=0,unbound_tendon_case_untouched=True,
        output_sha256=dump(w/"spanish-nutritivo-documentary-lane.jsonl.gz",[q]),production_changed=False)
    (w/"spanish-nutritivo-documentary-lane-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

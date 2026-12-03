"""Verify the previously unbound strict Latin prefix continuations in six languages."""
from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
import gzip,json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

# Each candidate has been checked against the language-specific donor wording.
EXPECTED={
 "1058":("es","inventar","in-"),"1073":("it","inventare","in-"),
 "1109":("en","efficacious","ex-"),"11852":("en","attend","ad-"),
 "12292":("ru","дистрибуция","dis-"),"12341":("ru","эвакуация","ex-"),
 "12509":("fr","inversion","in-"),"12541":("it","inversione","in-"),
 "12824":("de","Involution","in-"),"2766":("it","acclamazione","ad-"),
 "3266":("en","excursion","ex-"),"3716":("es","contradicción","contra-"),
 "4283":("en","inflexion","in-"),"4325":("it","inflessione","in-"),
 "6730":("fr","illuminer","in-"),"8592":("en","impatient","in-"),
}
def run(w):
    r={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    g=load(w,"exact-classical-strict-known-prefix-bridge-candidates","output_sha256")
    q=gzip.decompress((w/"classical-exact-model-route-evidence.jsonl.gz").read_bytes())
    if sha256(q).hexdigest()!=json.loads((w/"classical-model-route-receipt.json").read_text())["exact_route_sha256"]:
        raise ValueError("exact language donor receipt changed")
    native={a["archive_id"]:a for a in map(json.loads,q.splitlines())}
    out=[]
    for a in g:
        i=a["archive_id"];key=i.rsplit(":",1)[-1];before=r[i];src=native[i]
        if (a["language"],a["word"],a["first_component"])!=EXPECTED[key] or src["status"] not in {
            "independent_single_historical_head","independent_directed_classical_chain_on_exact_native_scope"}:
            raise ValueError("not this independently checked literal scope: "+i)
        if (before["family"],before["lexeme"],before["sense"])!=(a["family"],a["lexeme"],a["sense"]) or before["documented_model"] not in (None,a["stable_model"]):
            raise ValueError("current exact model history or lexical identity drift")
        if not a["reference"][2] or any(
            any(z[-1]!="ordinary_exact_dictionary_ancestry" for z in path) for n,k,path in a["reference"][2]
        ):
            raise ValueError("strict native chain cannot substitute an inferred morphological edge")
        out.append(a|dict(
          decision_reason="An independently pinned national donor and an exact classical etymon path reach the previously corroborated independent Latin root prefix. No ending match or disputed family decision is used.",
          exact_archive_reading_wordclass=src["archived_pos"],explicitly_examined_history=True,
          unresolved_latest_owner_readings_kept_separate=True))
    if len(out)!=len(EXPECTED):raise ValueError("one or more explicitly reviewed paths is missing")
    p=dict(exact_direct_historical_prefix_scopes=len(out),languages=sorted({a["language"] for a in out}),
        no_membership_added=True,production_changed=False,
        output_sha256=dump(w/"known-classical-prefix-direct-archived-scopes.jsonl.gz",out))
    (w/"known-classical-prefix-direct-archived-scopes-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

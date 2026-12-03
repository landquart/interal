"""Review exact archived readings from a second, finite native derivation pass."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

KEEP={
    "297":("fr","pédalage","Action de pédaler.","pédaler","age",[
      "https://www.cnrtl.fr/definition/p%C3%A9dalages",
      "Explicit subentry of PÉDALER; the archived activity is stated directly."],"nom"),
    "6165":("es","localización","finding, location","localizar","ción",[
      "https://dle.rae.es/localizaci%C3%B3n",
      "Sense 1a links the action to localizar and exemplifies finding a person, matching the archived reading rather than a filming location."],"noun"),
    "7028":("en","mentalistic",None,"mentalist","ic",[
      "https://www.merriam-webster.com/dictionary/mentalistic",
      "Adjective in its psychological sense, contrasting with behaviorism; the exact archived mental-state reading and explicit formation clause are preserved separately."],"adj"),
}
HOLD={
    "12698":("vocaliste","Outside borrowing still unexcluded; do not use the surface local base."),
    "6166":("localizador","The DLE suffix clause accompanies ticket identifiers and location scouts, not the archived translation professional; the source verb ID denotes finding, not cultural adaptation."),
    "9276":("portabilité","The specific software sense still has a possible independent English source; do not inherit from the earlier French carrying adjective."),
    "9296":("reportero","Contested modern formation versus earlier borrowing remains held."),
}
def run(w):
    archive={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    out=[];hold=[];counts=Counter()
    for p in load(w,"serial-second-wave-candidate-witnesses","output_sha256"):
        scope=p["archive_id"];i=scope.rsplit(":",1)[1]
        a,b=archive[scope],archive[p["source_scope"]]
        if any(q["authority"]!="exact_confirmed_archive_scope" for q in (a,b)) or a["family"]!=b["family"] or a["language"]!=b["language"]:
            raise ValueError("candidate is not a matching pair of already confirmed archive records")
        if i in HOLD:
            word,why=HOLD[i]
            if a["word"]!=word or (i=="6166" and not all(s in a["gloss"] for s in ("adapts","culture"))):
                raise ValueError("withheld reading changed")
            hold.append(dict(scope=scope,word=word,state="held",reason=why))
            continue
        l,h,g,base,suf,src,pos=KEEP[i]
        if (a["language"],a["word"],b["word"],p["second_suffix"])!=(l,h,base,suf) or (g is not None and a["gloss"]!=g):
            raise ValueError("exact archive reading changed")
        if i=="7028" and ("mental states" not in a["gloss"] or "mentalism" not in b["gloss"]):
            raise ValueError("expected independent contemporary psychological readings")
        if (b["documented_model"],b["documented_first_component"])!=(p["stable_model"],p["first_component"]) or a["documented_model"] not in (None,p["stable_model"]):
            raise ValueError("earliest documented predecessor no longer matches")
        if not all(q[1][0] in ("explicit_native_direct_suffix_clause","typed_exact_suffix") for q in p["documentary_loci"]):
            raise ValueError("candidate lacks exact independent source text witness")
        out.append(dict(archive_id=scope,family=a["family"],language=l,word=h,lexeme=a["lexeme"],sense=a["sense"],
            first_component=p["first_component"],stable_model=p["stable_model"],exact_archive_POS=pos,reference=src+p["documentary_loci"],
            expected_existing_first_source_scope=p["source_scope"],decision_reason="The exact archived reading shares the already documented earliest component; the new local suffix is later.",
            membership_unchanged=True,frequency_transferred=False,model_pool_closed=False,production_changed=False))
        counts[l]+=1
    q=dict(scoped_serial_derivatives=len(out),by_language=dict(counts),held=hold,frequency_transferred=False,
           production_changed=False,output_sha256=dump(w/"verified-serial-second-wave-archive-histories.jsonl.gz",out))
    (w/"verified-serial-second-wave-archive-histories-receipt.json").write_text(json.dumps(q,indent=2,sort_keys=True)+"\n")
    print(q)
if __name__=="__main__":
    cli=ArgumentParser();cli.add_argument("--work",type=Path,required=True)
    run(cli.parse_args().work)

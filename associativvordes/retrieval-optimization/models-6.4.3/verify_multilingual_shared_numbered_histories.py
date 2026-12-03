"""Lift only explicitly documented recipient histories after a shared numbered ancestor is verified."""
from argparse import ArgumentParser
from pathlib import Path
import json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

D="https://www.duden.de/rechtschreibung/"
R="https://dle.rae.es/"
T="https://www.treccani.it/vocabolario/"
F="https://www.cnrtl.fr/etymologie/"
M="https://www.merriam-webster.com/dictionary/"
# archived scope, language, current head, gloss witness, publisher, lemma POS
CLUSTERS={
 "1000":(
  ("1022","de","Event","Veranstaltung",D+"Event","noun"),
  ("1040","fr","événement","событие",F+"%C3%A9v%C3%A9nement","nom"),
  ("1050","es","evento","событие",R+"evento","noun"),
  ("1065","it","evento","fait qui survient",T+"evento/","noun"),
 ),
 "11148":(
  ("11163","de","stationär","Stationnaire",D+"stationaer","adj"),
  ("11178","fr","stationnaire","sans avancer ni rétrograder",F+"stationnaire","adjectif"),
 ),
 "11703":(
  ("11701","en","temporal","Relating to time",M+"temporal","adj"),
  ("11726","es","temporal","relating to time",R+"temporal","adj"),
  ("11728","es","temporalidad","Cualidad de lo temporal",R+"temporalidad","noun"),
  ("11735","it","temporale","del o relativo al tempo",T+"temporale1/","adj"),
  ("11737","it","temporalità","temporality",T+"temporalita/","noun"),
 ),
 "3144":(
  ("3163","fr","crédule","доверчивый",F+"cr%C3%A9dule","adjectif"),
  ("3174","es","crédulo","доверчивый",R+"cr%C3%A9dulo","adj"),
  ("3176","es","credulidad","gullibility",R+"credulidad","noun"),
  ("3185","it","credulo","доверчивый",T+"credulo/","adj"),
  ("3187","it","credulità","l'essere ingenuo",T+"credulita/","noun"),
 ),
 "8810":(
  ("8809","en","suspend","подвешивать",M+"suspend","verb"),
  ("8832","fr","suspendre","objet en l’air",F+"suspendre","verbe"),
  ("8847","es","suspender","to suspend",R+"suspender","verb"),
  ("8848","es","suspensión","hanging, dangling",R+"suspensi%C3%B3n","noun"),
  ("8862","it","sospendere","non tocchino terra",T+"sospendere/","verb"),
  ("8863","it","sospensione","blocco temporaneo",T+"sospensione/","noun"),
 ),
}
ROLE={
"1000":"The publisher gives the older Latin eventus/evenire branch, or explicitly names evenire as the earlier French base. A later -ment or secondary borrowing does not duplicate the same first prefix.",
"11148":"The exact static reading comes through stationarius and statio. The root noun formation predates the later adjective.",
"11703":"The time-related adjective or derived temporalitas names temporalis, distinct from temple-related or weather words.",
"3144":"The publisher identifies credulus or credulitas in the credulity reading. The later abstract-noun suffix inherits the first Latin formation.",
"8810":"The exact recipient entry traces to suspendere or suspensio in a documented scope; the independently named Latin sub- plus pendere precedes later noun morphology.",
}
def run(w):
    ar={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    seed={a["archive_id"].split(":")[-1]:a for a in load(w,"classical-numbered-ancestor-roles","output_sha256")}
    out=[]
    for id,cases in CLUSTERS.items():
        b=seed[id];scope=b["archive_id"];model=b["stable_model"]
        _,_,family,lang,*suffix=model.split(":")
        if ar[scope]["documented_model"]!=model:raise ValueError(("prior numbered model not found at exact scope",scope))
        for sid,l,h,gl,url,pos in cases:
            target="et11:membership:"+sid
            a=ar[target];key=":".join(["stage643","model",family,l,*suffix])
            if (a["word"],a["language"],a["family"],a["authority"])!=(h,l,b["family"],"exact_confirmed_archive_scope") or gl not in a["gloss"] or a["documented_model"] not in (None,key):
                raise ValueError(("exact archive reading could not be retained",target))
            out.append(dict(archive_id=target,language=l,word=h,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
                stable_model=key,first_component=b["first_component"],common_classical_proof_scope=scope,
                exact_archive_POS=pos,reference=[url,*b["reference"][1:]],decision_reason=ROLE[id],
                no_cross_language_frequency_transfer=True,membership_unchanged=True,model_pool_closed=False,production_changed=False))
    p=dict(verified_exact_current_recipient_scopes=len(out),classical_starting_models=len(CLUSTERS),
           omitted_unresolved_cross_sense_examples=["German chemical Suspension"],
           production_changed=False,output_sha256=dump(w/"multilingual-shared-numbered-ancestor-histories.jsonl.gz",out))
    (w/"multilingual-shared-numbered-ancestor-histories-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(p)
if __name__=="__main__":
    p=ArgumentParser();p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)

"""Bind the owner's exact lexical decisions without overwriting source evidence or production."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,gzip
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load

RULES={
 "4432":("fr","format","form","Dimensions caractéristiques","noun","-at","native-suffix:dimension-format:-at",
         "Treat this scope as the distinct French forme + -at formation, not the Italian transport model.",
         ["https://www.cnrtl.fr/etymologie/format"]),
 "664":("en","auditory","aud","relating to hearing","adj","-torius","latin-pivot:auditorius",
         "Treat the auditory adjective as an independent audire-based first formation, not the auditor agent branch.",
         ["https://www.merriam-webster.com/dictionary/auditory"]),
}
REJECT=[
 ("11245","contraindre","verb","Obliger quelqu’un par la force"),("11249","contrainte","noun","Violence qu’on exerce contre quelqu’un")
]
KEY="stage643:model:strig:fr:prefix:together:con"
PENDING="et11:membership:11876"
def run(w):
    a={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    bind=[];out=[]
    for i,(l,word,f,g,p,aff,sub,why,links) in RULES.items():
        k="et11:membership:"+i;row=a[k];m=f"stage643:model:{f}:{l}:{sub}"
        if (row["word"],row["family"],row["language"],row["authority"])!=(word,f"et11:family:{f}",l,"exact_confirmed_archive_scope") or g not in row["gloss"] or row["documented_model"] not in (None,m):raise ValueError(("owner decision not referring to that exact unresolved reading",i))
        bind.append(dict(archive_id=k,word=word,language=l,family=row["family"],lexeme=row["lexeme"],sense=row["sense"],
          exact_archive_POS=p,first_component=aff,stable_model=m,decision_reason=why,
          reference=["owner_exact_methodological_resolution_20261203T0720Z",*links],
          warranted_lane="owner_resolved_experimental_model_not_an_independent_etymology_label",
          competing_published_chronology_retained=True,membership_unchanged=True,frequency_transferred=False,production_changed=False))
    for i,wrd,p,g in REJECT:
        r=a["et11:membership:"+i]
        if r["word"]!=wrd or r["language"]!="fr" or r["authority"]!="no_working_admissibility_claim" or g not in r["gloss"] or r["documented_model"] is not None:
            raise ValueError(("owner denial not referring to an unaffiliated exact archived reading",i))
        out.append(dict(archive_id=r["scope"],family="et11:family:strig",word=wrd,language="fr",POS=p,lexeme=r["lexeme"],sense=r["sense"],model=KEY,
          decision="excluded_as_non_admissible_historical_form_only_in_strig_family",owner_resolution_UTC="2026-12-03T07:20Z",
          inherited_etymological_connection_not_denied=True,excluded_other_word_classes=False,historical_raw_frequency_evidence_retained=True,
          production_changed=False))
    t=a[PENDING]
    if t["word"]!="tendon" or t["language"]!="fr" or t["documented_model"] is not None:
        raise ValueError("the non-adjudicated anatomical French route changed")
    exclusion=dict(archive_id=t["scope"],word=t["word"],language=t["language"],family=t["family"],lexeme=t["lexeme"],
      sense=t["sense"],POS="noun",decision="owner_do_not_count_exact_anatomical_reading_as_derivative",
      provenance="owner_exact_methodological_resolution_20261203T0723Z",
      no_normative_candidate_or_provisional_representative=True,archive_and_sources_preserved=True,
      etymology_remains_disputed=True,other_readings_excluded=False,production_changed=False)
    n="owner-exact-model-decisions-20261203"
    d=dict(owner_formation_decisions=len(bind),owner_non_admissibility_decisions=len(out),production_changed=False,
      decisions_are_not_scientific_independent_labels=True,
      model_output_sha256=dump(w/(n+"-formations.jsonl.gz"),bind),
      exclusion_output_sha256=dump(w/(n+"-exclusions.jsonl.gz"),out),
      derivative_rank_exclusion_output_sha256=dump(w/(n+"-derivative-rank-exclusions.jsonl.gz"),[exclusion]),
      derivative_rank_only_exclusions=1,
      documented_unresolved_historical_route_without_representative_permission={"scope":PENDING,"word":"tendon","reading":t["gloss"],
        "status":"French derivation versus Greek anatomical historical borrowing remains source-dependent",
        "citations":["https://www.cnrtl.fr/etymologie/tendon","https://www.dictionnaire-academie.fr/article/A9T0683","https://www.medioevi.it/index.php/medioevi/article/download/141/132#page=6"],
        "now_excluded_from_derivative_rank_by_explicit_owner_decision":True})
    (w/(n+"-receipt.json")).write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
    # Standard packet, with the unchanged independent evidence receipt above.
    n2=n+"-formations"
    (w/(n2+"-receipt.json")).write_text(json.dumps({"output_sha256":d["model_output_sha256"],"production_changed":False,
      "not_a_blind_annotation_sample":True},indent=2)+"\n")
    print(d)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)

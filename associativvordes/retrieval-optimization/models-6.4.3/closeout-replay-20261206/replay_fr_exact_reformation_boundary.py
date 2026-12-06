"""Non-committing exact-scope scenarios for inherited versus remodeled lexical formatives."""
from pathlib import Path
import gzip
import json
import sys
import audit_es_asimil_compound_history_sensitivity as engine

CASES = (
    ("solu",10843,"solvant","Liquide ou agent qui a la propriété de dissoudre",
     {"Re-formation of dissolvant with inherited first separation prefix":"stage643:model:solu:fr:prefix:separation:dis",
      "Learned solvere formation directly with -ant on an analogical dissolvant model":"counterfactual:fr:solu:learned-deverbal:-ant"},
     {"primary_editorial_learned_derivative_and_exact_solvent_noun":"https://www.dictionnaire-academie.fr/article/A9S2045",
      "historical_editorial_reformation_from_dissolvant":"https://www.cnrtl.fr/etymologie/solvant"},
     "The TLFi donor formulation and Académie prototype formulation are compatible about the analogical relationship but differ in how the first lexically independent step is represented. Distinguish form history from inherited comparison models; neither is an assumed proven assignment."),
    ("spec",11000,"rétrospectif","Qui regarde en arrière.",
     {"Earlier independent spectare written stem relative to spec":"stage643:model:spec:fr:latin-pivot:specto",
      "Productive retro- first directly on the spec stem as recorded in the alternate frozen analysis":"counterfactual:fr:spec:prefix:back:retro"},
     {"editorial_compound_on_spectare_and_literal_archive_adjective":"https://www.dictionnaire-academie.fr/article/A9R2313",
      "historical_editorial_spect-stem_and_diachronic_adjective":"https://www.cnrtl.fr/etymologie/r%C3%A9trospectif"},
     "The exact scope is the adjective looking back, not a noun film retrospective. Académie gives spectare, TLFi writes the spect- stem from Latin words such as spectare; the frozen alternative connects retro- directly to specio. The distinction is the first earlier independently lexical formative, not the mere spelling -ct."),
)

def replay(root,owner,freq,pack):
    c=engine.read(owner)
    results={}
    for family,n,word,gloss,paths,refs,explanation in CASES:
        scope=f"et11:membership:{n}"
        a=json.loads(c.execute("select payload from archival_diagnostic where id=?",(scope,)).fetchone()[0])
        if a["word"]!=word or not a["gloss"].startswith(gloss): raise ValueError('archival reading drift')
        engine.LANG="fr"
        engine.FAMILY=f"et11:family:{family}"
        engine.ROWS={scope:(word,f"et11:lexeme:{n}",f"et11:sense:{n}")}
        engine.PATHS=paths
        got=engine.run(root,owner,freq,pack)
        got.pop("historical_primary_references",None)
        got['identity'][0].update(frozen_gloss=a["gloss"],frozen_locator=a["locator"])
        got['sources']=refs
        got['claim']=explanation
        results[word]=got
    return {"schema":"stage643-fr-exact-reformation-sensitivity/1","results":results,
            "actual_binding_changes":0,"actual_membership_changes":0,"global_certifications":0}

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))

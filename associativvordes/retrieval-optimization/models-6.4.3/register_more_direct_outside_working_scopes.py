"""Verify additional distinct experimental lexical targets without normative promotion."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json,sys
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql

ROOTS={
 "déshériter":("hériter","dés","prefix","https://www.dictionnaire-academie.fr/article/A9D1876"),
 "démesure":("mesure","dé","prefix","https://www.cnrtl.fr/etymologie/d%C3%A9mesure"),
 "conoscitore":("conosc","itore","suffix","https://www.treccani.it/vocabolario/conoscitore/"),
 "lumeggiare":("lum","eggiare","suffix","https://www.treccani.it/vocabolario/lumeggiare/"),
 "lumicino":("lum","icino","suffix","https://www.treccani.it/vocabolario/lumicino/"),
 "strettezza":("strett","ezza","suffix","https://www.treccani.it/vocabolario/strettezza/"),
}
def read(w,name):
    h=json.loads((w/(name+"-receipt.json")).read_text())
    b=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
    if sha256(b).hexdigest()!=h["output_sha256"]:raise ValueError("source scope drift")
    return list(map(json.loads,b.splitlines()))
def run(w,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("changed original model archive")
    profiles=read(w,"more-outside-lexical-source-profiles")
    proof={x["word"]:x for x in read(w,"reviewed-new-direct-lexical-base-routes")}
    sys.path.insert(0,str(repo/"evaluation-stage-3.3"));from reference import frequency
    cfg=json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]
    out=[]
    with sql(base) as b:
        for p in profiles:
            q=proof[p["word"]]
            w0=p["word"]
            if p["frequency_scope_status"]!="scoped_positive_original_input":continue
            stem,form,klass,url=ROOTS[w0]
            if w0!=(form+stem if klass=="prefix" else stem+form):raise ValueError("surface relation does not preserve exact documented base stem")
            src=q["formation_hypothesis"]; base_scope,=q["exact_base_scope"]
            b0=b.execute("SELECT language,word,family,role FROM archival_diagnostic WHERE id=?",(base_scope[0],)).fetchone()
            if b0!=(p["language"],src["donor"],p["family"],"base") or src["kind"]!=klass or q["primary_dictionary"]!=url:
                raise ValueError("wrong exact family base, word, or authority")
            obs={x["source"]:dict(state="ambiguous",lo=x["ipm"][0],hi=x["ipm"][1]) for x in p["original_source_observations"]}
            f=frequency({x["id"]:x["category"] for x in cfg if x["language"]==p["language"]},obs)["F"]
            if any(abs(float(a)-z)>1e-9 for a,z in zip(f,p["working_scope_bound"])):
                raise ValueError("independent proof F mismatch")
            out.append(dict(working_scope=f"stage643:outside:{p['language']}:{w0}:{p['scope']}",
               family=p["family"],word=w0,language=p["language"],part_of_speech=p["scope"],documented_direct_component=src,
               exact_verified_family_base=base_scope,stem_preserved_under_attested_native_formation=True,
               extra_validation="no earlier independent prefix inferred from a surface substring",
               working_admissibility_supported=True,normative_membership_added=False,
               lexical_F=p["working_scope_bound"],exact_scope_arithmetic_independent=True,
               complete_candidate_inventory=False,final_representative=None))
    h=dict(new_experimental_proof_scopes=len(out),nominal_archive_changed=False,
      independent_arithmetic_scopes=len(out),certified_representatives=0,production_changed=False,
      output_sha256=dump(w/"bound-more-outside-working-scopes.jsonl.gz",out))
    (w/"bound-more-outside-working-scopes-receipt.json").write_text(json.dumps(h,indent=2,sort_keys=True)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)

"""Record two independently validated outside lexical/model scopes without a closed horizon."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip,json,sys
from pathlib import Path
from inventory_model_frequency_scopes import dump,sql,BASE_LOCK,digest

AD={
 "strictement":("fr","strict","-ment","https://www.dictionnaire-academie.fr/article/A9S3021"),
 "strettamente":("it","stretto","-mente","https://www.treccani.it/vocabolario/stretto1/"),
}
def run(work,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("working admissibility snapshot differs")
    r=json.loads((work/"outside-adverbs-exact-lexical-corpus-profiles-receipt.json").read_text())
    p=gzip.decompress((work/"outside-adverbs-exact-lexical-corpus-profiles.jsonl.gz").read_bytes())
    if sha256(p).hexdigest()!=r["output_sha256"]:raise ValueError("different exact lexical frequency forms")
    s=json.loads((work/"reviewed-new-direct-lexical-base-routes-receipt.json").read_text())
    b=gzip.decompress((work/"reviewed-new-direct-lexical-base-routes.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=s["output_sha256"]:raise ValueError("different documentary formation")
    doc={x["word"]:x for z in b.splitlines() if (x:=json.loads(z))["word"] in AD}
    sys.path.insert(0,str(repo/"evaluation-stage-3.3"));from reference import frequency
    cfg=json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]
    output=[]
    with sql(base) as d:
        for a in map(json.loads,p.splitlines()):
            w=a["word"];l,target,aff,url=AD[w];x=doc[w]
            rt,=[y for y in x["exact_base_scope"] if y[-1]==target]
            can=d.execute("SELECT word,role,family FROM archival_diagnostic WHERE id=? AND language=?",(rt[0],l)).fetchone()
            stem=w.removesuffix(aff[1:])
            expected_stem=target+"e" if l=="fr" else target[:-1]+"a"
            if stem!=expected_stem:raise ValueError("documentary base plus regular gender form and suffix do not preserve the controlled stem")
            if can!=(target,"base",a["family"]) or a["first_component"]!=aff or x["proof_status"]!="documentary_direct_candidate_confirmed_not_member":
                raise ValueError("not attached to the exact existing family base")
            obs={o["source"]:dict(state="ambiguous",lo=o["ipm"][0],hi=o["ipm"][1]) for o in a["original_sources"]}
            expected=frequency({k["id"]:k["category"] for k in cfg if k["language"]==l},obs)["F"]
            if any(abs(float(y)-z)>1e-9 for y,z in zip(expected,a["F"])):raise ValueError("independent Decimal replay failed")
            # No alternative spelling of the normative root is introduced; the
            # suffix attaches to the exact already documented national base or
            # its regular adjectival inflection before an adverbial suffix.
            key=f"stage643:outside:{l}:{w}:adverb"
            output.append(dict(experimental_working_scope=key,word=w,language=l,family=a["family"],
               lexeme_type="adverb",model=f"stage643:model:strig:{l}:native-suffix:adverbial:{aff}",
               exact_existing_base=rt,base_history=url,new_head_documentary_source=x["primary_dictionary"],
               nondeformation_supported_by_documented_existing_base=True,
               lexeme_F=a["F"],independent_arithmetic_passed=True,
               working_admissibility_supported=True,normative_membership_added=False,
               candidate_inventory_complete=False,final_representative=None))
    h=dict(new_experimental_proof_scopes=len(output),normative_changes=0,
           independently_recomputed=len(output),certified_representatives=0,production_changed=False,
           output_sha256=dump(work/"bound-outside-adverbs-working-hypotheses.jsonl.gz",output))
    (work/"bound-outside-adverbs-working-hypotheses-receipt.json").write_text(json.dumps(h,indent=2,sort_keys=True)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)

"""Bind native French derivations only with exact first base and no competing TLFi route."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump

EXEC={
 "9266":("portage","porter","-age","stage643:model:port:fr:native-suffix:action:-age"),
 "4122":("ferreux","fer","-eux","stage643:model:ferr:fr:native-suffix:material:-eux"),
 "4124":("ferrite","fer","-ite","stage643:model:ferr:fr:native-suffix:mineral:-ite"),
}
def load(w,file,receipt,field):
    b=gzip.decompress((w/file).read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/receipt).read_text())[field]:raise ValueError("documentary source drift")
    return list(map(json.loads,b.splitlines()))
def run(w):
    scopes=load(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    s={q["scope"].split(":")[-1]:q for q in scopes}
    a=load(w,"fr-tlfi-audited-exact-formation-cues.full.jsonl.gz","fr-tlfi-audited-exact-formation-cues.full-receipt.json","output_sha256")
    docs={x["word"]:x for x in a}
    keep={}
    for word in ("format","tendon"):
        c=[q for q in docs[word]["reviewed_clues"] if q.get("base_in_exact_archive_family")]
        if len(c)!=1 or not c[0]["local_alternative_hypothesis"]:raise ValueError("competing history may not be silently discarded")
        keep[word]=dict(source=docs[word]["exact_article"],rule="conflicting historical derivation or loan remains unresolved")
    out=[]
    for i,(w0,b,comp,code) in sorted(EXEC.items()):
        q=s[i];a=docs[w0]
        hist=[x for x in a["reviewed_clues"] if x.get("base")==b and x.get("first_candidate_component")==comp
             and q["family"] in x.get("base_in_exact_archive_family",[]) and not x["local_alternative_hypothesis"]]
        if (q["word"],q["language"],q["authority"])!=(w0,"fr","exact_confirmed_archive_scope") or q["documented_model"] not in (None,code) or len(hist)!=1 or [q["scope"],q["family"]] not in a["scope_loci"]:
            raise ValueError("first suffix did not bind an exact admitted base and derivative")
        out.append(dict(archive_id=q["scope"],family=q["family"],language="fr",word=w0,lexeme=q["lexeme"],sense=q["sense"],
            first_component=comp,stable_model=code,reference=a["exact_article"],
            decision_reason="The exact TLFi history explicitly derives this independent reading from the recorded accepted national base "+b+" with "+comp+".",
            current_scope_normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    r=dict(exact_current_direct_native_variants=len(out),alternative_records_held=keep,
      output_sha256=dump(w/"fr-tlfi-declared-base-suffix-models.jsonl.gz",out),production_changed=False)
    (w/"fr-tlfi-declared-base-suffix-models-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)

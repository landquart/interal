"""Keep abs- under the already known local ab-/abs- model for the same Latin verb."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL
from verify_english_gcide_first_models import load

RENAMES={
 "11765":("en","abstinent","away:ab","ab-",("11766",)),
 "11790":("fr","abstinent","away:ab","ab-",("11791",)),
 "11828":("it","astinente","distance:abs","abs-",("11824","11825")),
}
def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("pinned ancient source changed")
    rex=[m[0] for m in E.finditer(ls.read_bytes()) if m[1]==b"n242"]
    root,=rex
    if b"abs-t" not in H.search(root)[1] or b"<etym>teneo</etym>" not in root:
        raise ValueError("classical source does not identify the same derived lexical verb")
    rows={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    out=[]
    for id,(l,word,branch,aff,anchors) in RENAMES.items():
        k="et11:membership:"+id;a=rows[k]
        old=f"stage643:model:ten:{l}:prefix:away:abs"
        new=f"stage643:model:ten:{l}:prefix:{branch}"
        matches=[rows["et11:membership:"+x] for x in anchors]
        if a["word"]!=word or a["language"]!=l or a["family"]!="et11:family:ten" or a["documented_model"] not in (old,new) or any(x["documented_model"]!=new or x["documented_first_component"]!=aff for x in matches):
            raise ValueError(("not the same well-anchored local allomorph",id))
        out.append(dict(archive_id=k,word=word,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
            previous_model=old,previous_first_component="abs-",canonical_model=new,canonical_first_component=aff,
            lexical_anchor_scopes=[x["scope"] for x in matches],retained_source_form="abs-tineo",
            proof=[LS_URL,"n242",sha256(root).hexdigest()],reason="Same documented historical verb; Latin abs- is the ab- variant before t in this root. Use the already proven local branch label, not a duplicate.",
            source_frequency_unchanged=True,membership_unchanged=True,production_changed=False))
    n="abstineo-exact-local-allomorph-consolidation"
    r=dict(exact_local_metadata_reconciliations=len(out),production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n");print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--lewis",type=Path,required=True);a=p.parse_args();run(a.work,a.lewis)

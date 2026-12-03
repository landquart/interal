"""Check if older unresolved aliases are displayed in the exact owner registry."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json,re
from docx import Document
from compare_owner_registry_snapshot_to_verified_models import HEAD,LANG,ROW,FORM,WORD,norm
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load
OWNER="2592c8ebe8a20c49756bf07d0c823baf67458dad8de406f0304be1ca6177e7da"
def run(w,base,owner):
    if (digest(base),digest(owner))!=(BASE_LOCK,OWNER):raise ValueError("old exact registry frame changed")
    ws=load(w,"stage643-development-family-alias-candidate-routes","output_sha256")
    names=defaultdict(set)
    with sql(base) as d:
        for k,f,p in d.execute("SELECT id,form,payload FROM query_metadata"):
            if not k.startswith("et11:element:"):continue
            j=json.loads(p)
            for x in {f,*j.get("previous_labels",[])}:
                if isinstance(x,str):names[x].add(k.replace(":element:",":family:"))
    old=defaultdict(list);current=None
    for n,p in enumerate(Document(owner).paragraphs,1):
        text=p.text.strip(); heading=HEAD.fullmatch(text)
        if p.style.name=="Heading 1" and heading:
            current=heading[2];continue
        m=ROW.fullmatch(text)
        if not current or not m or m[1] not in LANG or len(names[current])!=1:continue
        f,=names[current];l=LANG[m[1]]
        parts=re.split(r"\.\s*(?:Базовые формы|Моделей без представителя|Отложено|Без представителя)\s*[:—]",m[2],maxsplit=1)[0]
        for chunk in parts.rstrip(".").split(";"):
            q=FORM.fullmatch(chunk)
            if q and WORD.fullmatch(q[1].strip()):
                old[f,l,norm(q[1])].append([n,current,l,q[2]])
    states=Counter();result=[]
    for a in ws:
        if len(a["current_possible_family_ids"])!=1:raise ValueError("working alias not precisely targeted")
        f,=a["current_possible_family_ids"];word=norm(a["word"])
        hits=old[f,a["language"],word]
        if len(hits)==1:
            states["exact_prior_owner_display_spelling"]+=1
            result.append(dict(scope=a["stable_archive_scope"],word=word,language=a["language"],family=f,
                 precise_word_document_paragraph=hits[0],same_candidate_exact_meaning_not_assumed=True,
                 no_normative_assignment_or_representative_promotion=True,do_not_read_as_independent_gold=True))
        else:states["no_unique_prior_owner_display_spelling"]+=1
    r=dict(total_development_alias_candidates_reviewed=len(ws),states=dict(states),production_changed=False,
           output_sha256=dump(w/"development-alias-current-owner-registry-corroboration.jsonl.gz",result))
    (w/"development-alias-current-owner-registry-corroboration-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","owner"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.owner)

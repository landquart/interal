"""Compare the owner's earlier displayed representatives without using them as independent labels."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import re,json,unicodedata
from docx import Document
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load

LANG={"Английский":"en","Немецкий":"de","Французский":"fr","Испанский":"es","Итальянский":"it","Русский":"ru"}
IPM=r"[0-9]+(?:[.,][0-9]+)?(?:[–—-](?:\?|[0-9]+(?:[.,][0-9]+)?))?"
ROW=re.compile(r"^([^:]+):\s*(.*)$")
HEAD=re.compile(r"^\s*(\d+)\.\s*(\S(?:.*?\S)?)\s+[—–]\s+.+$")
FORM=re.compile(r"^\s*([^()]+?)(?:\s*\([^()]+\))?\s*\(("+IPM+r")\)\s*$")
WORD=re.compile(r"^[^\W\d_]+(?:[ ’'-][^\W\d_]+)*$",re.U)
def norm(w):
    return unicodedata.normalize("NFC",w.strip())
def compare(w,base,owner):
    if digest(base)!=BASE_LOCK:raise ValueError("archival input drift")
    with sql(base) as d:
      names=defaultdict(set)
      for k,f,p in d.execute("SELECT id,form,payload FROM query_metadata"):
        row=json.loads(p); aliases=row.get("previous_labels",[]) if isinstance(row,dict) else []
        for s in {f,*aliases}:
            if isinstance(s,str) and k.startswith("et11:element:"):names[s].add(k.replace(":element:",":family:"))
    r=load(w,"integrated-model-scope-evidence","scope_sha256")
    by=defaultdict(list)
    for x in r:
        if x["role"] in {"representative","member"} and x["authority"] in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}:
            by[x["family"],x["language"],norm(x["word"])].append(x)
    doc=Document(owner); live=None; tabs=Counter();known=defaultdict(list); locs=[]
    for line,p in enumerate(doc.paragraphs,1):
        s=p.text.strip(); h=HEAD.fullmatch(s)
        if p.style.name=="Heading 1" and h:
            live=h[2];tabs["old_numbered_family_headings"]+=1;continue
        m=ROW.fullmatch(s)
        if not live or not m or m[1] not in LANG:continue
        l=LANG[m[1]]
        values=re.split(r"\.\s*(?:Базовые формы|Моделей без представителя|Отложено|Без представителя)\s*[:—]",m[2],maxsplit=1)[0]
        families=names[live]
        tabs[l,"language_representative_lines"]+=1
        if len(families)!=1:
            tabs[l,"ambiguous_or_unmatched_family_heading_fit"]+=1;continue
        family,=families
        for token in values.rstrip(".").split(";"):
            t=FORM.fullmatch(token)
            if not t or not WORD.fullmatch(t[1].strip()):
                if token.strip():tabs[l,"nonliteral_old_display_item_held"]+=1
                continue
            word=norm(t[1]); rr=by[family,l,word]
            if len(rr)!=1:
                tabs[l,"nonunique_or_missing_current_exact_archive_scope"]+=1;continue
            q=rr[0]
            if not q["documented_model"]:
                tabs[l,"aligned_prior_lexeme_but_No_current_first_model"]+=1;continue
            tabs[l,"aligned_exact_old_listed_head_has_current_first_model"]+=1
            a=dict(old_owner_listed_word=word,old_doc_paragraph=line,
               old_printed_IPM=t[2],old_family_label=live,current_scope=q["scope"],current_lexeme=q["lexeme"],
               family=family,language=l,working_model=q["documented_model"],actual_current_F=q["frequency_F"])
            locs.append(a);known[q["documented_model"]].append(a)
    duplicates=[]
    for key,m in sorted(known.items()):
        j={a["current_lexeme"]:a for a in m}
        if len(j)>1:
            b=list(j.values()); duplicates.append(dict(model=key,
                earlier_display_several_now_in_one_current_documented_model=b,
                worker_does_not_change_any_previous_owner_decision=True,
                does_not_certify_new_representative=True,
                complete_candidate_pool_proven=False))
    receipt=dict(source_sha256=digest(owner),earlier_listed_representative_rows_not_independent_gold=True,
        earlier_numbered_family_headings=tabs["old_numbered_family_headings"],
        prior_display_status_counts=[[l,s,n] for (l,s),n in sorted((k,v) for k,v in tabs.items() if isinstance(k,tuple))],
        exact_aligned_with_current_first_model=len(locs),current_documentary_models_with_several_earlier_listed_words=len(duplicates),
        old_frequency_unchanged=True,production_changed=False,
        output_sha256=dump(w/"owner-display-stage643-model-reconciliation.jsonl.gz",duplicates))
    (w/"owner-display-stage643-model-reconciliation-receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print({k:v for k,v in receipt.items() if k!="prior_display_status_counts"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for j in ("work","base","owner"):p.add_argument("--"+j,type=Path,required=True)
    z=p.parse_args();compare(z.work,z.base,z.owner)

"""Reconcile the exact official CORPES DFL lemma/POS rows with the approved list."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal
import json
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
PIN="16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb"
URL="https://www.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv"
SID="es/corpes_xxi.lemma.cleaned_ipm6.json"
POS={"noun":"N","adj":"A","adv":"R","verb":"V"}
def read_loci(path):
    raw=defaultdict(list);forms=0
    with path.open(encoding="utf-8") as f:
        for n,s in enumerate(f,1):
            a=s.rstrip("\n").split("\t")
            if len(a)!=9 or not a[5].strip().isdigit():continue
            if not a[2].strip():
                forms+=1;continue
            w=a[2].strip();loc=[n,a[4].strip(),int(a[5].strip()),Decimal(a[6].strip().replace(",",".")),a[1].strip()]
            raw[w].append(loc)
    return raw,forms

def run(work,p,repo,member):
    if (digest(p),digest(member))!=(PIN,MEMBER_LOCK):raise ValueError("invalid official source or frozen scope")
    f=repo/"frequency lists"/SID
    locked={w:(int(rank),Decimal(v)) for rank,line in json.loads(f.read_text(),parse_float=Decimal).items() for w,v in line.items()}
    loci,forms=read_loci(p)
    ok={w for w,(_,v) in locked.items() if loci[w] and sum(x[3] for x in loci[w])==v}
    if len(ok)!=101435:raise ValueError("exact original approved aggregate reconciliation changed")
    out=[];states=Counter()
    with sql(member) as d:
        for i,fam,w,lex,sense,p in d.execute("""SELECT x.archive_id,x.family,x.word,x.lexeme,x.sense,a.pos FROM development_archive_crosswalk x
          JOIN archive_evidence a ON a.id=x.archive_id
          WHERE x.language='es' AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note') AND a.archive_status='confirmed'
          ORDER BY x.archive_id"""):
            if p not in POS:continue
            code=POS[p]; rows=loci[w]; typed=[x for x in rows if x[1]==code]
            if w not in locked:status="absent_approved_literal_row"
            elif w not in ok:status="approved_original_aggregate_mismatch_no_transfer"
            elif not typed or not any(x[3]>0 for x in typed):status="no_positive_requested_type"
            else:status="reconciled_labeled_lemma_POS"
            states[status]+=1
            fipm=sum(x[3] for x in typed) if status=="reconciled_labeled_lemma_POS" else None
            out.append(dict(archive_id=i,family=fam,language="es",word=w,lexeme_id=lex,sense_id=sense,
              approved_source_id=SID,grammatical_code=code,source_status=status,
              exact_POS_loci=[[n,t,c,str(r),r0] for n,t,c,r,r0 in typed],
              positive_lemma_POS_ipm=str(fipm) if fipm is not None else None,
              standalone_lexeme_frequency_automatically_asserted=False,sense_frequency_asserted=False))
    r=dict(original_source=URL,original_sha256=PIN,original_lemma_POS_rows=sum(len(x) for w,x in loci.items() if x),
      documented_surface_rows=forms,approved_exact_spelling_sum_reconciliations=len(ok),
      approved_spelling_rows=len(locked),unreconciled_approved_spellings_count=len(set(locked)-ok),
      scoped_observation_counts=dict(states),
      pos_scope_sha256=dump(work/"corpes-original-lemma-pos-scopes.jsonl.gz",out),production_changed=False)
    (work/"corpes-original-lemma-pos-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","p","repo","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.p,a.repo,a.member)

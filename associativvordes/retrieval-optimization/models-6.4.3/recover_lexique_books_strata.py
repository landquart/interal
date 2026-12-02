"""Reconcile French book-frequency lemma/POS strata with the already approved list."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv
from decimal import Decimal,ROUND_HALF_UP
import json
from pathlib import Path
from inventory_model_frequency_scopes import digest,sql,dump
from reconcile_french_prefix_pool import LEXBOOK,LEX_LOCK

POS={"noun":"NOM","verb":"VER","adj":"ADJ","adv":"ADV"}
UNIT=Decimal(".000001")
def run(work,membership,repo,book):
    if digest(book)!=LEX_LOCK:raise ValueError("wrong original Lexique 3.83 TSV")
    wanted={}
    with sql(membership) as d:
        for i,f,w,lex,sense,p in d.execute("""SELECT a.id,c.family,c.word,c.lexeme,c.sense,a.pos
            FROM archive_evidence a JOIN development_archive_crosswalk c ON a.id=c.archive_id
            WHERE c.language='fr' AND a.archive_status='confirmed' AND
            c.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')"""):
            if p in POS:wanted[i]=(f,w,lex,sense,POS[p])
    words={v[1] for v in wanted.values()}
    published={}
    root=repo/"frequency lists"/LEXBOOK
    for k,row in json.loads(root.read_text(),parse_float=Decimal).items():
        for w,ipm in row.items():
            if w in words:published[w]=(k,Decimal(ipm))
    raw=defaultdict(list)
    with book.open(encoding="utf8",newline="") as f:
        for n,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if r["lemme"] in words and r["ortho"]==r["lemme"] and r["islem"]=="1":
                raw[r["lemme"]].append((n,r["cgram"],Decimal(r["freqlemlivres"])))
    out=[];stats=Counter()
    for i,(f,w,x,s,p) in sorted(wanted.items()):
        table=raw[w];expected=published.get(w)
        group=defaultdict(set)
        for n,q,c in table:group[q].add(c)
        if not expected:why="no_approved_spelling_aggregate";val=None
        elif not table:why="no_original_literal_lemma_row";val=None
        elif any(len(v)>1 for v in group.values()):why="multiple_homograph_values_in_same_pos_group";val=None
        elif sum((next(iter(v)) for v in group.values()),Decimal(0)).quantize(UNIT,rounding=ROUND_HALF_UP)!=expected[1]:
            why="original_pos_values_do_not_reproduce_approved_total";val=None
        elif not group[p] or not next(iter(group[p])):why="no_positive_for_exact_requested_pos";val=None
        else:
            val=next(iter(group[p]))
            why="narrower_book_pos_stratum" if val<expected[1] else "reconciled_book_lemma_pos_aggregate"
        stats[why]+=1
        out.append({"archive_id":i,"family":f,"lemma":w,"lexeme_id":x,"sense_id":s,"pos":p,"status":why,
                    "book_source":LEXBOOK,"published_rank":expected[0] if expected else None,
                    "pos_candidate_ipm":str(val) if val is not None else None,"original_rows":[[n,q,str(v)] for n,q,v in table],
                    "continued_no_sense_allocation":True,"production_changed":False})
    rec={"archive_scopes":len(out),"source_policy":"compare only exact reproducible aggregates; no same-POS homograph allocation",
        "source_original_sha256":LEX_LOCK,"approved_source_sha256":digest(root),"state_counts":dict(stats),
        "sha256":dump(work/"lexique-book-pos-scope-observations.jsonl.gz",out),"production_changed":False}
    (work/"lexique-book-pos-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","membership","repo","book"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.membership,a.repo,a.book)

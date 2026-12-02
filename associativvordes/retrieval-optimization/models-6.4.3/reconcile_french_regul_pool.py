"""Rank a fully specified subpool; keep unapproved search candidates outside the claim."""
from collections import defaultdict
from argparse import ArgumentParser
import csv
from decimal import Decimal
import json
from pathlib import Path
from recover_corpus_pos_strata import PINS,read_fr
from inventory_model_frequency_scopes import digest,sql,dump
from review_frequency_model_frontier import recalc,WEB
from reconcile_french_prefix_pool import LEX_LOCK,LEXBOOK
from model_frequency_proof_gate import select
from replay_raw_ipm_sources import same

F="et11:family:regul";M="stage643:model:regul:fr:ment"
TASK={
  "règlement":("211","NOUN","NOM","https://www.cnrtl.fr/definition/r%C3%A8glement"),
  "réglementer":("218","VERB","VER","https://www.dictionnaire-academie.fr/article/A9R1341"),
  "réglementation":("219","NOUN","NOM","https://www.cnrtl.fr/etymologie/r%C3%A9glementation"),
}
def run(w,base,member,repo,wiki,books):
    if digest(wiki)!=PINS["fr"] or digest(books)!=LEX_LOCK:raise ValueError("typed source changed")
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    xx=defaultdict(list);yy=defaultdict(list)
    for i,j,lem,pos,value in read_fr(wiki,set(TASK)):
        if value>0:xx[lem].append((i,pos,value))
    with books.open(encoding="utf8",newline="") as f:
        for n,r in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if r["lemme"] in TASK and r["ortho"]==r["lemme"] and r["islem"]=="1":
                yy[r["lemme"]].append((n,r["cgram"],Decimal(r["freqlemlivres"])))
    rows=[];pools=[]
    with sql(base) as a,sql(member) as d:
        for t,(aid,px,py,ref) in TASK.items():
            look=d.execute("""SELECT a.word,a.archive_status,x.family,x.lexeme,x.sense,x.linkage
                   FROM archive_evidence a JOIN development_archive_crosswalk x ON a.id=x.archive_id WHERE a.id=?""",(aid,)).fetchall()
            z="et11:lexeme:"+aid;s="et11:sense:"+aid
            if look!=[(t,"confirmed",F,z,s,"exact_archival_scope")]:raise ValueError("archival scope changed")
            if len(xx[t])!=1 or len(yy[t])!=1 or (xx[t][0][1],yy[t][0][1])!=(px,py):raise ValueError("ambiguity of corpus lexeme")
            documented={WEB:float(xx[t][0][-1]),LEXBOOK:float(yy[t][0][-1])}
            b=json.loads(a.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(t,)).fetchone()[0])
            bounds=[]
            for q in b["observations"]:
                sid=q["source"];lo=0;hi=q["upper_IPM"]
                if sid in documented:
                    if not any(x["spelling"]==t and x["match"]=="exact" and same(x["ipm"],documented[sid]) for x in q["hits"]):raise ValueError("typed source and approved spelling total not reconciled")
                    lo=hi=documented[sid]
                if any(x["match"]!="exact" for x in q["hits"]):hi=None
                bounds.append({"source":sid,"ipm":[lo,hi]})
            freq,ipm=recalc(bounds,cfg);scope="et11:membership:"+aid
            rows.append({"word":t,"scope":scope,"lexeme":z,"sense":s,"family":F,"model":M,"first_component":"-ment",
              "F":freq,"weighted_ipm":ipm,"F_for_lemma_not_one_sense":True,"source":ref,"sources_ipm":bounds,
              "raw_source_locations":{"lexik":xx[t][0][0],"lexique":yy[t][0][0]},"representative_in_global_model":None})
            pools.append({"scope":scope,"lexeme":z,"F":freq,"model":M,"confirmed_membership":True,"first_component_proven":True,"exact_lexeme_frequency":True,"excluded":False})
        others=sorted({w for (w,) in d.execute("SELECT word FROM search_evidence WHERE query='et11:element:regul' AND language='fr'") if w.startswith(("règlement","réglement")) and w not in TASK})
        others+=["réglementaire","réglementairement"]
    rank=select(M,pools,True)
    if select(M,pools,False)["representative_lexeme"]:
        raise ValueError("closed subpool must not transfer to an open inventory")
    leader=next((r["word"] for r in rows if r["lexeme"]==rank["representative_lexeme"]),None)
    remaining=[r["word"] for r in rows if r["lexeme"] in rank["possible_lexemes"]]
    dominated=[r["word"] for r in rows if r["lexeme"] not in rank["possible_lexemes"]]
    receipt={"model":M,"verified_subpool_size":len(rows),"strict_leader_in_explicit_subpool":leader,"remaining_possible_in_subpool":remaining,
        "dominated_exact_subpool_members":dominated,
        "competing_unreviewed_spelling_or_variant_routes":sorted(set(others)),
        "final_global_representative":None,"frontier_is_complete":False,
        "sha256":dump(w/"fr-regul-ment-model-profiles.jsonl.gz",rows),"production_changed":False}
    (w/"fr-regul-ment-model-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","repo","wiki","books"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.repo,a.wiki,a.books)

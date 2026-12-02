"""Reconcile a small exact model frontier and retain proof for still-open pools."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import math
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from inventory_model_frequency_scopes import sql,dump,digest
from recover_corpus_pos_strata import read_fr,PINS
from replay_raw_ipm_sources import WEIGHT,score,same

LS="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
WEB="fr/lexik.wikipedia.lemma.cleaned_ipm6.json"
def recalc(obs,source_cfg):
    cat=defaultdict(list)
    for a in obs:cat[source_cfg[a["source"]]["category"]].append(a["ipm"])
    tot=math.fsum(WEIGHT[k] for k in cat)
    out=[];iws=[]
    for j in (0,1):
        f=math.fsum(WEIGHT[k]/tot*score(None if any(x[j] is None for x in v) else math.fsum(x[j] for x in v)/len(v)) for k,v in cat.items())
        out.append(min(100,f))
        iws.append(None if any(x[j] is None for v in cat.values() for x in v) else math.fsum(WEIGHT[k]/tot*math.fsum(x[j] for x in v)/len(v) for k,v in cat.items()))
    return out,iws

def run(work,base,membership,repo,fr,lewis):
    if digest(fr)!=PINS["fr"] or digest(lewis)!=LS:raise ValueError("documentary input differs from prior lock")
    b=lewis.read_bytes()
    la={}
    for k in ("n41432","n45590"):
        finding=re.search(rb'<entryFree\b[^>]*\bid="'+k.encode()+rb'"[^>]*>.*?</entryFree>',b,re.S)
        if not finding:raise ValueError("expected historical lemma absent")
        la[k]=sha256(finding[0]).hexdigest()
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    raw=defaultdict(list)
    for n,r,w,p,x in read_fr(fr,{"restreindre","nombreux","sonore","règlement","réglementer","réglementation"}):
        if x>0:raw[w].append((n,r,p,x))
    replay=json.loads((work/"replay54/index.json").read_text())
    current={r["id"]:r for lane in ("working","frequencyPending","deferred","excluded") for r in replay[lane]}
    expected={"sonnerie":"fr-son-erie","salero":"es-sal-ero","règlement":"fr-reg-ment"}
    control=[];compare=[]
    for m in replay["modelRegistry"]["models"]:
        if not m["working"]:continue
        (s,)=m["working"];r=current[s];w=r["scope"]["lemma"]
        if m["component"]["id"]!=expected[w]:raise ValueError("previous selected lexical model changed")
        ob=[{"source":a["sourceId"],"ipm":a["ipm"]} for a in r["frequency"]["observations"]]
        new,we=recalc(ob,cfg)
        if not all(same(a,b) for a,b in zip(new,r["frequency"]["interval"])):raise ValueError("independent arithmetic mismatch")
        blockers=[{"scope":q,"lemma":current[q]["scope"]["lemma"],"sense":current[q]["identity"].get("gloss"),"frequency_F":current[q]["frequency"].get("interval")} for q in m["openCompetitors"]]
        reason="frontier_incomplete"
        if w=="sonnerie":
            if [b["lemma"] for b in blockers]!=["sonore"]:raise ValueError("stale pending model competitor")
            compare.append({"work_scope":s,"competing_scope":blockers[0]["scope"],"competing_lemma":"sonore","result":"not_same_first_formation",
              "explanation":"TLFi documents Latin sonorus for sonore and French sonner + -erie for sonnerie. The earlier unassigned adjective cannot compete inside the -erie model.",
              "sources":["https://www.cnrtl.fr/etymologie/sonore","https://www.cnrtl.fr/definition/sonnerie"],
              "other_undocumented_frontier_candidates_not_cleared":True})
        elif w=="règlement":
            if [b["lemma"] for b in blockers]!=[w]:raise ValueError("stale alleged homonym")
            compare.append({"work_scope":s,"competing_scope":blockers[0]["scope"],"competing_lemma":w,
               "result":"same_documented_first_formation_not_same_sense",
               "explanation":"TLFi lists payment and normative readings under one noun, from régler + -ment. Keep both exact identity IDs and readings. Do not transfer corpus total to an individual reading or retire other genuine -ment derivatives.",
               "sources":["https://www.cnrtl.fr/definition/r%C3%A8glement","https://www.dictionnaire-academie.fr/article/A9R1341","https://www.cnrtl.fr/etymologie/r%C3%A9glementation"],
               "other_undocumented_frontier_candidates_not_cleared":True})
        else:
            compare.append({"work_scope":s,"competing_scope":None,"competing_lemma":"salera",
              "result":"new_scoped_candidate_not_approved_or_ranked",
              "explanation":"RAE distinguishes salt containers in salero and regional salera from the salting facility saladero. Salera merits a model comparison; never merge differing forms from suffix shape alone.",
              "sources":["https://dle.rae.es/salero","https://dle.rae.es/salera","https://dle.rae.es/saladero"],
              "other_undocumented_frontier_candidates_not_cleared":True})
        control.append({"model":m["id"],"scope":s,"word":w,"language":r["scope"]["language"],"F_verified":new,
                        "weighted_ipm_verified":we,"source_observations":ob,"former_open_competitors":blockers,
                        "selected":None,"why":reason})
    with sql(base) as db,sql(membership) as ep:
        p,=ep.execute("SELECT verdict FROM owner_boundary_resolution WHERE id='et11:membership:11243'").fetchone()
        if p!="owner_accepted_exact_national_correspondence":raise ValueError("new exact scope is not owner approved")
        plans=[
          ("11243","et11:family:strig","restreindre","VERB","re-",
           "Independent historical prefix Latin re- + stringere, carried by the explicitly documented French borrowing of restringere.",
           ["https://www.cnrtl.fr/definition/restreindre","Lewis & Short n41432 and n45590"]),
          ("8323","et11:family:numer","nombreux","ADJ","-eux",
           "Direct French nombre + -eux. Classical numerosus is a comparison, not the route into the current French adjective.",
           ["https://www.cnrtl.fr/etymologie/nombreux","https://www.cnrtl.fr/etymologie/nombre/nom"]),
        ]
        extra=[]
        for i,f,w,pos,component,formation,refs in plans:
            relevant=[x for x in raw[w] if x[2]==pos]
            if len(relevant)!=1:raise ValueError("raw lemma/POS not singular")
            line,rid,_,value=relevant[0]; archived,=db.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(w,)).fetchone()
            approved=json.loads(archived); obs=[]
            for a in approved["observations"]:
                upper=a["upper_IPM"];lo=0;sid=a["source"]
                if any(h["match"]!="exact" for h in a["hits"]):upper=None
                if sid==WEB:
                    if not any(x["match"]=="exact" and x["spelling"]==w and same(x["ipm"],float(value)) for x in a["hits"]):
                        raise ValueError("raw positive row and approved source do not agree")
                    lo=float(value)
                obs.append({"source":sid,"ipm":[lo,upper]})
            F,ipm=recalc(obs,cfg)
            if F[0]<=0:raise ValueError("known lexical evidence cannot resolve to zero")
            extra.append({"archived_membership":"et11:membership:"+i,"exact_lexeme":"et11:lexeme:"+i,"exact_sense":"et11:sense:"+i,
               "family":f,"language":"fr","word":w,"documentary_model_component":component,"source_chain_proof":formation,
               "dictionary_refs":refs,"historical_record_pins":la if w=="restreindre" else {},
               "lexeme_frequency_observations":obs,"source_lexical_attestation":{"line":line,"source_pin":PINS["fr"],"raw_id":rid,"raw_ipm":str(value),
                       "allocation":"lexeme_after_exact_documentary_pos_review_not_one_sense"},
               "F":F,"weighted_ipm":ipm,"selected_representative":None,"model_pool_closed":False})
    if len(control)!=3 or len(extra)!=2:raise ValueError("frontier audit coverage changed")
    receipt={"original_working_cases_replayed":len(control),"direct_documentary_refinements":len(compare),"new_exact_lexeme_frequency_profiles":len(extra),
       "original_4_9_arithmetic_mismatches":0,"required_formula_changed":False,"final_representatives_claimed":0,
       "historic_working_scopes_sha256":dump(work/"replayed-working-model-frontiers-3.jsonl.gz",control),
       "frontier_component_review_sha256":dump(work/"exact-frontier-component-reviews-3.jsonl.gz",compare),
       "new_lexical_profiles_sha256":dump(work/"exact-model-corpus-profiles-2.jsonl.gz",extra),
       "production_changed":False}
    (work/"finite-working-frontier-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","membership","repo","fr","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.membership,a.repo,a.fr,a.lewis)

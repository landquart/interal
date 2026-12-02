"""Verify the exact French strig-/re- model frontier and isolate provable F domination."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import digest,sql,dump
from recover_corpus_pos_strata import read_fr,PINS
from review_frequency_model_frontier import recalc,WEB
from replay_raw_ipm_sources import same
from model_frequency_proof_gate import select

LEXBOOK="fr/lexique383.livres.lemma.cleaned_ipm6.json"
LEX_LOCK="637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
FAMILY="et11:family:strig"
MODE="stage643:model:strig:fr:prefix:re"
FORMS={
 "restreindre":("11243","VERB","VER","https://www.cnrtl.fr/definition/restreindre","Latin restringere combines re- with stringere."),
 "restriction":("11244","NOUN","NOM","https://www.cnrtl.fr/definition/restriction","Borrowing of Latin restrictio from restricting with already formed independent re-. -tio is later in this chain."),
 "restrictif":("11248","ADJ","ADJ","https://www.cnrtl.fr/definition/restrictif/adjectif","Learned formation from Latin restrictus, participle of restringere. The additional -if suffix does not create a distinct first model.")
}
OTHER={
 "strict":"verified_base_not_re_model",
 "contraindre":"candidate_con_prefix_and_no_re",
 "constriction":"confirmed_different_con_prefix",
 "détresse":"prior_de_or_distr_branch_not_re",
 "contrainte":"candidate_con_prefix_and_no_re",
 "stress":"first_branch_ambiguous_not_assigned",
}

def run(work,base,membership,repo,wiki,books):
    if digest(wiki)!=PINS["fr"] or digest(books)!=LEX_LOCK:raise ValueError("typed sources changed")
    source={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    by=defaultdict(list);bx=defaultdict(list)
    for ln,id,w,pos,ipm in read_fr(wiki,set(FORMS)):
        if ipm>0:by[w].append((ln,id,pos,ipm))
    with books.open(encoding="utf8",newline="") as f:
        for i,x in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if x["lemme"] in FORMS and x["islem"]=="1" and x["ortho"]==x["lemme"]:
                bx[x["lemme"]].append((i,x["cgram"],Decimal(x["freqlemlivres"])))
    with sql(base) as d,sql(membership) as e:
        historical={f:r for f,r in e.execute("SELECT word,id FROM archive_evidence WHERE family_label='strict' AND language='fr' AND archive_status='confirmed'")}
        if set(historical)!=set(FORMS)|set(OTHER):raise ValueError("archive model family census changed")
        search={w for (w,) in d.execute("SELECT word FROM proposal WHERE query='et11:element:strig' AND language='fr'")}
        search|={w for (w,) in e.execute("SELECT word FROM added_search_pair WHERE query='et11:element:strig' AND language='fr'")}
        out=[];rank=[]
        for w,(aid,wi,book,link,note) in FORMS.items():
            if historical[w]!=aid:raise ValueError("archive member changed")
            if w=="restreindre":
                (a,)=e.execute("SELECT verdict FROM owner_boundary_resolution WHERE id='et11:membership:11243'").fetchone()
                if a!="owner_accepted_exact_national_correspondence":raise ValueError("latest choice lost")
            else:
                a=e.execute("SELECT family,lexeme,sense,linkage FROM development_archive_crosswalk WHERE archive_id=?",(aid,)).fetchone()
                if a!=(FAMILY,"et11:lexeme:"+aid,"et11:sense:"+aid,"exact_archival_scope"):raise ValueError("exact archived competitor lost")
            A=by[w];B=bx[w]
            if len(A)!=1 or A[0][2]!=wi or len(B)!=1 or B[0][1]!=book:raise ValueError("original lexical rank not unique")
            archived,=d.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(w,)).fetchone()
            inputs=json.loads(archived)["observations"]
            positives={WEB:float(A[0][-1]),LEXBOOK:float(B[0][-1])}
            frequency=[]
            for ob in inputs:
                sid=ob["source"];lo=0;hi=ob["upper_IPM"]
                if sid in positives:
                    if not any(q["match"]=="exact" and q["spelling"]==w and same(q["ipm"],positives[sid]) for q in ob["hits"]):
                        raise ValueError("source lexical stratum doesn't reproduce cleaned approved value")
                    lo=positives[sid];hi=lo
                if any(h["match"]!="exact" for h in ob["hits"]):hi=None
                frequency.append({"source":sid,"ipm":[lo,hi]})
            F,Ip=recalc(frequency,source)
            rid="et11:membership:"+aid
            rank.append({"scope":rid,"lexeme":"et11:lexeme:"+aid,"F":F,"model":MODE,"confirmed_membership":True,
                         "first_component_proven":True,"exact_lexeme_frequency":True,"excluded":False})
            out.append({"scope":rid,"word":w,"family":FAMILY,"language":"fr","sense":"et11:sense:"+aid,
                "model":MODE,"first_independent_prefix":"re-","source":link,"source_reason":note,
                "F":F,"weighted_ipm":Ip,"attested_ipm":positives,"all_approved_source_bounds":frequency,
                "source_row_locators":{"wiki":A[0][0],"books":B[0][0]},"scope_frequency_is_lexical_not_single_sense":True})
    observed=select(MODE,rank,True)
    safe=select(MODE,rank,False)
    if safe["representative_lexeme"] or "et11:lexeme:11248" in observed["possible_lexemes"]:raise ValueError("strict dominance check drifted")
    integrity={"model":MODE,"current_confirmed_competitor_scopes":len(out),"bound_out_lexeme":"restrictif",
       "exact_remaining_contenders":sorted(r["word"] for r in out if r["scope"].replace(":membership:",":lexeme:") in observed["possible_lexemes"]),
       "final_representative":None,"final_reason":"The two remaining verified F intervals overlap; historic and unadmitted search routes cannot assign a third final contender.",
       "other_archival_family_scope_status":OTHER,"search_only_terms_not_admitted":sorted(search-set(historical)),
       "source_bytes":{"Lexique383-original":LEX_LOCK,"LeXiK":PINS["fr"]},
       "output_scope_sha256":dump(work/"fr-strig-re-prefix-model-profiles.jsonl.gz",out),"production_changed":False}
    (work/"fr-strig-re-prefix-model-receipt.json").write_text(json.dumps(integrity,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in integrity.items() if k not in ("search_only_terms_not_admitted","other_archival_family_scope_status")},flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","membership","repo","wiki","books"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.membership,a.repo,a.wiki,a.books)

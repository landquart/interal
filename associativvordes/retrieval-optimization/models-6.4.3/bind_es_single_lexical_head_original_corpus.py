"""Allocate only isolated lexeme/POS strata, retaining unknown other corpus bounds."""
from argparse import ArgumentParser
import gzip,re
from hashlib import sha256
import json
from pathlib import Path
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from recover_corpes_original_lemma_pos import SID,URL
from review_frequency_model_frontier import recalc

LABEL="spanish-single-lexical-head-original-corpus-bounds"
ES="b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"
CASES={
 "10930":("sonata","noun","N",["sonata"],12917,"46da82c1e86973185a742f8c19e47172684d744c4b35004140d0210115f1d8fe"),
 "3568":("tridente","adj","A",["having three teeth"],209921,"5c1c2d31659ad45750247038630a0635409357eb811adc518b05c0859e59e469"),
}

def run(w,base,repo,edition):
    if (digest(base),digest(edition))!=(BASE_LOCK,ES): raise ValueError("fixed archival or native source changed")
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SID)!=cfg[SID]["sha256"]:raise ValueError("approved lexical corpus spelling snapshot changed")
    cn="corpes-original-lemma-pos-scopes"
    corpes={r["archive_id"]:r for r in locked(w,cn+".jsonl.gz","corpes-original-lemma-pos-receipt.json","pos_scope_sha256")}
    nm="integrated-model-scope-evidence"
    archive={r["scope"]:r for r in locked(w,nm+".jsonl.gz",nm+"-receipt.json","scope_sha256")}
    pat=re.compile(rb'"word"\s*:\s*"(?:sonata|tridente)"')
    locals={k[0]:[] for k in CASES.values()}
    with gzip.open(edition,"rb") as f:
        for j,line in enumerate(f,1):
            if not pat.search(line):continue
            a=json.loads(line);word=a.get("word")
            if word not in locals or a.get("lang_code")!="es":continue
            expected=next(k[1] for k in CASES.values() if k[0]==word)
            if a.get("pos")!=expected:continue
            glosses=[v["glosses"] for v in a.get("senses",()) if v.get("glosses") and not v.get("form_of") and not v.get("alt_of")]
            if glosses:locals[word].append((j,sha256(line).hexdigest(),glosses))
    if j!=814137:raise ValueError("incomplete native edition")
    out=[]
    with sql(base) as db:
        for i,(word,pos,code,gloss,line,pin) in CASES.items():
            n="et11:membership:"+i
            a=archive[n];p=corpes[i]
            if locals[word]!=[(line,pin,[gloss])]:
                raise ValueError("several source-native heads or senses remain")
            if ((p["word"],p["lexeme_id"],p["sense_id"],p["family"],p["grammatical_code"],p["source_status"])
                !=(word,a["lexeme"],a["sense"],a["family"],code,"reconciled_labeled_lemma_POS") or
                (a["word"],a["language"],a["authority"])!=(word,"es","exact_confirmed_archive_scope") or not a["documented_model"]):
                raise ValueError("approved typed corpus scope not exactly cross-linked")
            v=float(p["positive_lemma_POS_ipm"])
            raw,=db.execute("SELECT payload FROM spelling_frequency WHERE language='es' AND word=? AND mode='exact'",(word,)).fetchone()
            observed=[];allocated=False
            for z in json.loads(raw)["observations"]:
                s=z["source"];hi=None if any(x["match"]!="exact" for x in z["hits"]) else z["upper_IPM"];lo=0
                if s==SID:
                    prev=[t["ipm"] for t in z["hits"] if t["spelling"]==word and t["match"]=="exact"]
                    if not prev or min(prev)+5.01e-7<v or v<=0:raise ValueError("no compatible exact spelling aggregate")
                    lo=hi=v;allocated=True
                observed.append(dict(source=s,ipm=[lo,hi]))
            if not allocated:raise ValueError("named typed source not considered")
            F,weight=recalc(observed,cfg)
            if not (F[0]>0 and F[0]<=F[1]):raise ValueError("invalid lower frequency evidence")
            out.append(dict(scope=n,language="es",family=a["family"],word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=a["documented_first_component"],model=a["documented_model"],F=F,weighted_ipm=weight,ipm_by_source=observed,
                reference=[URL,"https://dle.rae.es/"+word],typed_exact_source_locators={SID:[v,p["exact_POS_loci"],URL]},
                positive_unique_current_PoS_lexical_loc=[ES,line,pin],no_specific_sense_frequency_allocated=True,final_representative=None,production_changed=False))
    rc=dict(exact_corpus_lexical_head_frequency_intervals=len(out),withheld_same_POS_polysemy_guards=["mortificar","vivificar","modesto","dentición"],
        source_pins_required=True,only_one_source_allocates_by_POS=True,positive_sense_frequency_asserted=False,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","edition"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.base,a.repo,a.edition)

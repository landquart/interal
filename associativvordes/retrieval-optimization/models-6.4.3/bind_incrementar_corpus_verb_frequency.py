"""Allocate the original CORPES verb count only to the uniquely attested lexeme."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from recover_corpes_original_lemma_pos import SID,URL
from review_frequency_model_frontier import recalc

LABEL="corpes-incrementar-single-verb-frequency"
WORD="incrementar"
CAP="5034a4611b00fee9d0e8d0a6e866c66fea0ac7d7d80101691d96a8427e95a9b8"
DICT="https://dle.rae.es/incrementar"
EXPECTED=[
    ("b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427",814137,17937,
     "8489a1ca246f3d803660bd4e2485f49b20f36e67b5c758b54f51781bd4cc6346",["to increment, to increase, to rise"]),
    ("206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1",1019825,97671,
     "34ff565aa5c064aa0dc6152412a598dd483a887c7818e316020d451e95daa4c8",["Hacer que algo crezca en valor, tamaño, número, importancia, etc."]),
]
def scan(p,expected):
    pin,n,j,h,gloss=expected
    if digest(p)!=pin:raise ValueError("fixed dictionary edition changed")
    pattern=re.compile(rb'"word"\s*:\s*"incrementar"')
    seen=[]
    with gzip.open(p,"rb") as f:
        for i,b in enumerate(f,1):
            if not pattern.search(b):continue
            r=json.loads(b)
            if (r.get("word"),r.get("pos"),r.get("lang_code"))!=(WORD,"verb","es"):continue
            ordinary=[q["glosses"] for q in r["senses"] if q.get("glosses") and not q.get("form_of") and not q.get("alt_of")]
            if ordinary:seen.append((i,sha256(b).hexdigest(),ordinary))
    if i!=n or seen!=[(j,h,[gloss])]:
        raise ValueError("several source-native heads or senses remain")
    return [pin,j,h]

def run(w,base,repo,modern,native,excerpt):
    if (digest(base),digest(excerpt))!=(BASE_LOCK,CAP):raise ValueError("changed base or verified publisher excerpt")
    x=json.loads(excerpt.read_text())
    if (x["source"],x["capture_kind"],x["single_numbered_entry"],x["usage"])!=(
        DICT,"limited_editorial_excerpt_via_search_not_full_page","1. tr.: aumentar","Usado también como pronominal"):
        raise ValueError("official edition does not support one verb entry")
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SID)!=cfg[SID]["sha256"]:raise ValueError("approved lexical corpus spelling snapshot changed")
    i="3232"; n="et11:membership:"+i
    nm="integrated-model-scope-evidence"
    a,=[r for r in locked(w,nm+".jsonl.gz",nm+"-receipt.json","scope_sha256") if r["scope"]==n]
    p,=[r for r in locked(w,"corpes-original-lemma-pos-scopes.jsonl.gz","corpes-original-lemma-pos-receipt.json","pos_scope_sha256") if r["archive_id"]==i]
    if ((p["word"],p["lexeme_id"],p["sense_id"],p["family"],p["grammatical_code"],p["source_status"])
        !=(WORD,a["lexeme"],a["sense"],a["family"],"V","reconciled_labeled_lemma_POS") or
        (a["word"],a["language"],a["authority"],a["gloss"])!=(WORD,"es","exact_confirmed_archive_scope","to increment, to increase, to rise") or not a["documented_model"]):
        raise ValueError("approved typed corpus scope not exactly cross-linked")
    with ThreadPoolExecutor(2) as pool:
        m=pool.submit(scan,modern,EXPECTED[0])
        v=pool.submit(scan,native,EXPECTED[1])
        articles=[m.result(),v.result()]
    value=float(p["positive_lemma_POS_ipm"])
    with sql(base) as db:
        raw,=db.execute("SELECT payload FROM spelling_frequency WHERE language='es' AND word=? AND mode='exact'",(WORD,)).fetchone()
    observed=[];allocated=False
    for z in json.loads(raw)["observations"]:
        s=z["source"];hi=None if any(t["match"]!="exact" for t in z["hits"]) else z["upper_IPM"];lo=0
        if s==SID:
            prev=[t["ipm"] for t in z["hits"] if t["spelling"]==WORD and t["match"]=="exact"]
            if len(prev)!=1 or prev[0]+5.01e-7<value or value<=0:raise ValueError("no compatible exact spelling aggregate")
            lo=hi=value;allocated=True
        observed.append(dict(source=s,ipm=[lo,hi]))
    if not allocated:raise ValueError("named typed source not considered")
    F,weight=recalc(observed,cfg)
    if not (F[0]>0 and F[0]<=F[1]):raise ValueError("invalid lower frequency evidence")
    out=[dict(scope=n,language="es",family=a["family"],word=WORD,lexeme=a["lexeme"],sense=a["sense"],
           first_component=a["documented_first_component"],model=a["documented_model"],F=F,weighted_ipm=weight,ipm_by_source=observed,
           reference=[URL,[DICT,x["capture_kind"],CAP],*articles],typed_exact_source_locators={SID:[value,p["exact_POS_loci"],URL]},
           no_specific_sense_frequency_allocated=True,final_representative=None,production_changed=False)]
    rc=dict(exact_corpus_lexical_head_frequency_intervals=1,withheld_due_to_additional_official_POS_senses=["naturaleza","nacionalista"],
        source_pins_required=True,only_one_source_allocates_by_POS=True,positive_sense_frequency_asserted=False,production_changed=False,
        output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","modern","native","excerpt"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.base,a.repo,a.modern,a.native,a.excerpt)

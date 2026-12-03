"""Check two newly sourced adverbs end to end without changing the normative table."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
import csv,gzip,json,tarfile
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump
from recover_corpus_pos_strata import read_fr,PINS
from check_sanitas_original_corpus_slots import BOOK
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN
from recover_public_wac_unigrams import SOURCES,read_totals,norm_ipm
from review_frequency_model_frontier import recalc

def load(work,n):
    h=json.loads((work/(n+"-receipt.json")).read_text())
    r=gzip.decompress((work/(n+".jsonl.gz")).read_bytes())
    if sha256(r).hexdigest()!=h["output_sha256"]:raise ValueError("changed documentary candidate scope")
    return list(map(json.loads,r.splitlines()))
def run(work,repo,lexik,books,itmorph,wa):
    if (digest(lexik),digest(books),digest(itmorph))!=(PINS["fr"],BOOK,ARCHIVE_PIN):
        raise ValueError("different independently original corpus inputs")
    docs={r["word"]:r for r in load(work,"reviewed-new-direct-lexical-base-routes")}
    routes={r["word"]:r for r in load(work,"new-base-routes-after-terminal-form-screen") if r["word"] in {"strictement","strettamente"}}
    if set(routes)!={"strictement","strettamente"}:raise ValueError("expected complete two-candidate scope")
    with tarfile.open(itmorph,"r:gz") as z:
        t=z.extractfile("current_version/morph-it_048.txt")
        if t is None:raise ValueError("no independent morphological annotation")
        m=t.read()
    if sha256(m).hexdigest()!=MORPH_PIN:raise ValueError("wrong independent dictionary bytes")
    entries=[(i,b.decode("latin1").split("\t")) for i,b in enumerate(m.split(b"\n"),1) if b.startswith(b"strettamente\t")]
    if len(entries)!=1 or entries[0][1]!=["strettamente","strettamente","ADV"]:
        raise ValueError("Italian independent adverb scope isn't unique")
    frx=list(read_fr(lexik,{"strictement"}))
    if len(frx)!=1 or frx[0][3]!="ADV":raise ValueError("LeXiK adverb scope ambiguous")
    fbook=[]
    with books.open(encoding="utf8",newline="") as f:
        for n,a in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if a["lemme"]==a["ortho"]=="strictement" and a["islem"]=="1":
                fbook.append((n,a["cgram"],a["freqlemlivres"]))
    if len(fbook)!=1 or fbook[0][1]!="ADV":raise ValueError("book frequency ambiguous")
    _,pin,bod,den,_,rows,total=SOURCES["it"]
    if digest(wa)!=pin:raise ValueError("different Italian corpus")
    wds={"strettamente"}
    a,b,c,ss,locs=read_totals(wa,wds,wds)
    if (a,b,c)!=(rows,total,bod) or len(locs["strettamente"])!=1 or locs["strettamente"][0][1]!="strettamente":
        raise ValueError("wrong or broader case Italian corpus row")
    measured={
      "strictement":{"fr/lexik.wikipedia.lemma.cleaned_ipm6.json":(frx[0][4],frx[0][:4]),
                     "fr/lexique383.livres.lemma.cleaned_ipm6.json":(Decimal(fbook[0][-1]),fbook[0])},
      "strettamente":{"it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json":(
                    norm_ipm(ss["strettamente"],den),locs["strettamente"][0])},
    }
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    output=[]
    for w,z in routes.items():
        row=docs[w]
        if row["proof_status"]!="documentary_direct_candidate_confirmed_not_member" or z["pos"]!="adv":
            raise ValueError("known scoped adverb derivation drift")
        found=dict(z["exact_approved_spelling_rows"]);obs=[];evidence={}
        for s,x in cfg.items():
            if x["language"]!=z["language"]:continue
            xdata=found.get(s,[])
            high=max((v for _,_,v in xdata),default=None);low=0
            if s in measured[w]:
                y,point=measured[w][s]
                if len(xdata)!=1 or float(y)!=high:raise ValueError("published approved frequency disagrees with typed/labeled row")
                low=high
                evidence[s]={"positive_ipm":low,"source_locators":point}
            obs.append(dict(source=s,ipm=[low,high]))
        F,_=recalc(obs,cfg)
        output.append(dict(word=w,language=z["language"],family=z["family"],part_of_speech="adverb",
                           first_component=row["formation_hypothesis"]["earliest_candidate_component"],
                           independent_lexical_scope=row["primary_dictionary"],F=F,original_sources=obs,
                           positive_lexical_source_loci=evidence,
                           independently_labelled_lemma_or_Morph_it_scope=True,independent_sense_count=False,
                           candidate_ready_for_working_admissibility_replay=True,
                           normative_membership_changed=False,model_pool_closed=False,representative=None))
    r=dict(new_outside_lexical_candidate_scopes=len(output),new_normative_membership_changes=0,
           positive_source_scope_lanes=sum(len(x["positive_lexical_source_loci"]) for x in output),production_changed=False,
           output_sha256=dump(work/"outside-adverbs-exact-lexical-corpus-profiles.jsonl.gz",output))
    (work/"outside-adverbs-exact-lexical-corpus-profiles-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(output,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","repo","lexik","books","itmorph","wa"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.lexik,a.books,a.itmorph,a.wa)

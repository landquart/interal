"""Measure independent source-specific floors for selected outside documentary candidates."""
from argparse import ArgumentParser
from collections import defaultdict
from decimal import Decimal
import csv,gzip,json,tarfile
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump
from bind_outside_adverbs_to_exact_authorized_source_profiles import load
from recover_corpus_pos_strata import read_fr,PINS
from check_sanitas_original_corpus_slots import BOOK
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN
from recover_public_wac_unigrams import SOURCES,read_totals,norm_ipm
from review_frequency_model_frontier import recalc

FR={"déshériter":("verb","VERB","VER"),"démesure":("noun","NOUN","NOM")}
IT={"conoscitore":("noun","NOUN-M"),"lumeggiare":("verb","VER"),
    "lumicino":("noun","NOUN-M"),"strettezza":("noun","NOUN-F")}
def run(w,repo,lexik,books,itmorph,wa):
    if (digest(lexik),digest(books),digest(itmorph))!=(PINS["fr"],BOOK,ARCHIVE_PIN):raise ValueError("different approved-source lineage")
    docs={r["word"]:r for r in load(w,"reviewed-new-direct-lexical-base-routes")}
    routes={r["word"]:r for r in load(w,"new-base-routes-after-terminal-form-screen") if r["word"] in FR or r["word"] in IT}
    if set(routes)!=(FR.keys()|IT.keys()):raise ValueError("shape of lexical targets changed")
    inputs=defaultdict(list)
    for n,tag,wd,pos,freq in read_fr(lexik,FR.keys()):inputs[wd,"fr/lexik.wikipedia.lemma.cleaned_ipm6.json"].append((n,tag,pos,freq))
    with books.open(encoding="utf8",newline="") as x:
        for n,a in enumerate(csv.DictReader(x,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            if a["lemme"] in FR and a["lemme"]==a["ortho"] and a["islem"]=="1":
                inputs[a["lemme"],"fr/lexique383.livres.lemma.cleaned_ipm6.json"].append((n,a["lemme"],a["cgram"],Decimal(a["freqlemlivres"])))
    with tarfile.open(itmorph,"r:gz") as z:
        v=z.extractfile("current_version/morph-it_048.txt")
        if not v:raise ValueError("missing lexical identities")
        raw=v.read()
    if sha256(raw).hexdigest()!=MORPH_PIN:raise ValueError("wrong Morph-it asset")
    m=defaultdict(list)
    for i,r in enumerate(raw.split(b"\n"),1):
        x=r.rstrip(b"\r").decode("latin1").split("\t")
        if len(x)==3 and (x[0] in IT or x[1] in IT):m[x[0] if x[0] in IT else x[1]].append((i,*x))
    _,pin,bod,den,_,n,t=SOURCES["it"]
    if digest(wa)!=pin:raise ValueError("Italian approved-source raw data changed")
    a,b,c,sums,bycase=read_totals(wa,IT.keys(),IT.keys())
    if (a,b,c)!=(n,t,bod):raise ValueError("incomplete original Italian occurrence archive")
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    out=[];c=defaultdict(int)
    for wd,z in sorted(routes.items()):
        t=docs[wd];l=z["language"];kind=(FR if l=="fr" else IT)[wd][0]
        if t["proof_status"]!="documentary_direct_candidate_confirmed_not_member" or z["pos"]!=kind:raise ValueError("reviewed lexical scope changed")
        exact=dict(z["exact_approved_spelling_rows"]);obs=[];attested={}
        for s,v0 in cfg.items():
            if v0["language"]!=l:continue
            q=exact.get(s,[])
            hi=max((u[-1] for u in q),default=None);lo=0.0
            if l=="fr" and s in {"fr/lexik.wikipedia.lemma.cleaned_ipm6.json","fr/lexique383.livres.lemma.cleaned_ipm6.json"}:
                cls=FR[wd][1 if "/lexik." in s else 2]
                a=inputs[wd,s]
                if len(a)==1 and a[0][2]==cls and hi and float(a[0][-1])==hi:
                    lo=hi;attested[s]=[list(map(str,a[0]))]
            if l=="it" and "/sorted.it." in s:
                heads=m[wd]
                allowed=bool(heads and all(a[2]==wd and a[3].split(":")[0]==IT[wd][1] for a in heads))
                call=bycase[wd]
                if allowed and hi and float(norm_ipm(sums[wd],den))==hi:
                    lower=sum(n for _,x,n in call if x==wd)
                    if lower>0:
                        lo=float(norm_ipm(lower,den));attested[s]={"exact_case":call,"independent_lexical_scope":heads}
            obs.append(dict(source=s,ipm=[lo,hi]))
        q,_=recalc(obs,cfg)
        status="scoped_positive_original_input" if attested else "source_scope_still_open"
        c[l,status]+=1
        out.append(dict(word=wd,language=l,scope=kind,family=z["family"],source_proof=t["primary_dictionary"],working_scope_bound=q,
                        lexical_original_source_loci=attested,frequency_scope_status=status,
                        methodological_admissibility_and_first_model_assignment_separate=True,
                        normative_membership_changed=False,final_representative=None,original_source_observations=obs))
    r=dict(external_candidates_reviewed=len(out),exact_positive_lexical_sources=sum(len(x["lexical_original_source_loci"]) for x in out),
           external_exact_readings_supported=sum(bool(x["lexical_original_source_loci"]) for x in out),
           by_language_and_status=[[s,t,n] for (s,t),n in sorted(c.items())],production_changed=False,
           output_sha256=dump(w/"more-outside-lexical-source-profiles.jsonl.gz",out))
    (w/"more-outside-lexical-source-profiles-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","lexik","books","itmorph","wa"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.lexik,a.books,a.itmorph,a.wa)

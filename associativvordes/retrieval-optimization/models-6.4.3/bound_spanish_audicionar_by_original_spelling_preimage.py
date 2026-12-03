"""Estimate a deliberately overinclusive external audicionar wordform envelope."""
from argparse import ArgumentParser
from decimal import Decimal
import gzip,json,tarfile,unicodedata
from pathlib import Path
from audit_stanza_spanish_wordform_mass import RAW,DEN
from inventory_model_frequency_scopes import digest
from recover_corpes_original_lemma_pos import read_loci, PIN
from recover_corpus_pos_strata import read_es,PINS
from review_frequency_model_frontier import recalc

def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c))
def iscandidate(s):
    # The singular accented spelling is independently a noun only. The
    # unaccented spelling and all plurals are kept unless proved specific.
    return s.casefold()!="audición" and fold(s).startswith("audicion")
def run(work,repo,subs,slr21,corpes,lif):
    if (digest(slr21),digest(corpes),digest(lif))!=(RAW,PIN,PINS["es"]):raise ValueError("source version mismatch")
    subtitle=json.loads((work/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    cfg={a["id"]:a for a in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if a["language"]=="es"}
    obs=[];receipts={}
    for y in (2016,2018):
        r=subtitle[f"{y}-es"];p=subs/f"{y}-es.txt"
        if digest(p)!=r["original_sha256"]:raise ValueError("different subtitle source")
        hits=[];n=total=0
        for n,line in enumerate(p.open(encoding="utf-8"),1):
            title,count=line.rstrip("\r\n").rsplit(" ",1);v=int(count);total+=v
            if iscandidate(title):hits.append([n,title,v])
        if (n,total)!=(r["raw_line_count"],r["raw_corpus_count"]):raise ValueError("truncated original subtitles")
        maxc=sum(x[2] for x in hits);upper=maxc*1_000_000/min(total,r["reported_candidate_divisor"])
        obs.append(dict(source=r["approved_path"],ipm=[0,upper]))
        receipts[r["approved_path"]]=dict(rows=n,all_raw_tokens=total,max_regular_wordform_tokens=maxc,locators=hits)
    with tarfile.open(slr21,"r:gz") as p:
        m=p.extractfile("es_wordlist.json")
        if m is None:raise ValueError("missing Spanish wordform ledger")
        counts=json.load(m)
    c=sum(x for w,x in counts.items() if iscandidate(w))
    sid="es/es_wordlist.lemmatized_stanza_ipm6.json"
    obs.append(dict(source=sid,ipm=[0,c*1_000_000/DEN]))
    receipts[sid]=dict(rows=len(counts),max_regular_wordform_tokens=c,literal_audicionar_count=counts["audicionar"])
    loci,_=read_loci(corpes);v,=[x for x in loci["audicionar"] if x[1]=="V"]
    cp="es/corpes_xxi.lemma.cleaned_ipm6.json";l0="es/lifcach_1.1_all.lemma.cleaned_ipm6.json"
    t,=read_es(lif,{"audicionar"})
    reported_lif_pos=t[3]
    for s,value,loc in ((cp,v[3],(v[0],v[1],v[2])),(l0,t[4].quantize(Decimal(".000001")),(t[0],t[1],t[3]))):
        p=repo/"frequency lists"/s
        if digest(p)!=cfg[s]["sha256"]:raise ValueError("approved archive changed")
        locked,=[Decimal(a) for r in json.loads(p.read_text(),parse_float=Decimal).values() for w,a in r.items() if w=="audicionar"]
        if locked!=Decimal(value):raise ValueError("different verb-specific IPM")
        lo=float(value) if s==cp or reported_lif_pos=="V" else 0
        obs.append(dict(source=s,ipm=[lo,float(value)]))
        receipts[s]=dict(approved_spelling_IPM=float(value),positive_verb_IPM_allocated=bool(lo),
                         source_pos=("V" if s==cp else reported_lif_pos),locus=loc)
    f,_=recalc(obs,cfg)
    h=next(x for x in map(json.loads,gzip.open(work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz","rt")) if x["word"]=="audición")
    result=dict(word="audicionar",retains_ambiguous_wordforms=True,explicit_noun_only_exclusion="audición",
         approved_ranking_changed=False,source_assumption="conditional on full raw regular spelling preimage and approved transform conservation",
         matching_source_ledgers=receipts,conditional_F=f,accepted_incumbent_floor=h["F"][0],
         conditionally_noncompetitive=f[1]<h["F"][0],new_membership=False,production_changed=False)
    (work/"es-audicionar-original-wordform-envelope-receipt.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in result.items() if k!="matching_source_ledgers"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","subs","slr21","corpes","lif"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.subs,a.slr21,a.corpes,a.lif)

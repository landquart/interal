"""Review the Italian outer candidate in all three original approved source lanes."""
from argparse import ArgumentParser
from decimal import Decimal
import gzip,json,re,unicodedata
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest
from recover_public_wac_unigrams import SOURCES,read_totals,norm_ipm
from review_frequency_model_frontier import recalc

TARGET="radioaudizione"; FORMS={TARGET,"radioaudizioni"}
def fold(w):
    return "".join(c for c in unicodedata.normalize("NFD",w.casefold()) if not unicodedata.combining(c))
def run(work,repo,source,itwac,wheel):
    sr=json.loads((work/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if s["language"]=="it"}
    with ZipFile(wheel) as x:
        table=x.read("spacy_lookups_data/data/it_lemma_lookup.json.gz")
    lp=json.loads(gzip.decompress(table)); inv={u for u,v in lp.items() if fold(v)==TARGET}
    if inv:raise ValueError("previous hypothesis must include all corpus occurrences of inverse forms")
    research={}; spans=[]; full_hypothesis=[]
    form_regex=re.compile(r"^radio[- ]?audizion")
    for y in (2016,2018):
        inf=sr[f"{y}-it"]; p=source/f"{y}-it.txt"
        if digest(p)!=inf["original_sha256"]:raise ValueError("wrong subtitle source paper trail")
        ranks=[];n=0;all_counts=0
        for n,line in enumerate(p.open(encoding="utf8"),1):
            w,v=line.rstrip("\r\n").rsplit(" ",1);c=int(v);all_counts+=c
            if form_regex.search(fold(w)) or w in inv:ranks.append((n,w,c))
        if (n,all_counts)!=(inf["raw_line_count"],inf["raw_corpus_count"]):raise ValueError("inconsistent corpus census")
        target=inf["approved_path"];ap=repo/"frequency lists"/target
        if cfg[target]["sha256"]!=digest(ap):raise ValueError("wrong exact approved list")
        legal=[(i,w,x) for i,r in json.loads(ap.read_text()).items() for w,x in r.items() if form_regex.search(fold(w))]
        if ranks or legal:raise ValueError("candidate raw or approved findings need direct proof")
        research[str(y)]=dict(corpus_original_census=n,exact_raw_count=all_counts,matched=None,approved_prefix_matches=legal,
             status="no_contributing_spellings_in_this_complete_public_wordform_export",
             approved_transformation_exact_version_reproduced=False,source_sha256=digest(p))
        full_hypothesis.append(dict(source=target,ipm=[0,0]))
        spans.append(dict(source=target,ipm=[0,None]))
    _,pin,bod,den,_,row,total=SOURCES["it"]
    if digest(itwac)!=pin:raise ValueError("wrong original itWaC")
    n,t,b,s,obs=read_totals(itwac,FORMS,FORMS)
    if (n,t,b)!=(row,total,bod):raise ValueError("incomplete vocabulary-frequency source")
    wc=next(s for s in cfg if "sorted.it.lemma" in s)
    p=repo/"frequency lists"/wc
    if digest(p)!=cfg[wc]["sha256"]:raise ValueError("wrong frozen original approved itWaC basis")
    q={w:(rank,Decimal(a)) for rank,entry in json.loads(p.read_text(),parse_float=Decimal).items() for w,a in entry.items() if w in FORMS}
    if TARGET not in q or norm_ipm(s[TARGET],den)!=q[TARGET][1]:raise ValueError("candidate web IPM fails original exact reproduction")
    ipm=float(q[TARGET][1]);spans.append(dict(source=wc,ipm=[0,ipm]));full_hypothesis.append(dict(source=wc,ipm=[0,ipm]))
    normal,_=recalc(spans,cfg); bound_opt,_=recalc(full_hypothesis,cfg)
    r={"word":TARGET,"independent_head_dictionary":"https://www.treccani.it/vocabolario/radioaudizione/",
        "original_itwac_source_pin":pin,"itwac_source_records":n,"itwac_original_labels_by_form":obs,
        "reconciled_approved_itwac_spelling_ipm":str(q[TARGET][1]),"subtitle_proof":research,
        "published_spacy_lookup_sha256":sha256(table).hexdigest(),"public_lookup_other_input_forms_for_target":sorted(inv),
        "source_conservative_F":normal,"hypothesis_F_if_both_subtitle_exports_establish_approved_scope_zero":bound_opt,
        "source_coverage_changed":False,"no_approved_lexeme_frequency_or_manual_zero_asserted":True,
        "new_membership":False,"production_changed":False}
    (work/"it-radioaudizione-source-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo","source","itwac","wheel"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.source,a.itwac,a.wheel)

"""Bound observed Russian outside leads without converting absence or spelling into membership."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,dump,digest,sql
from scan_all_documented_model_neighbors import scan,norm
from review_frequency_model_frontier import recalc
from replay_raw_ipm_sources import broad

PIN="86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e"
MODELS={
 "stage643:model:form:ru:prefix:direction:in":("информация","form",r"^(?:(?:дез|пере|про|ре)информ|информ)[аио]"),
 "stage643:model:mod:ru:latin-pivot:modulus":("модель","mod",r"^(?:(?:с|ре|пере)модел|модел)[ьи]")
}
NAT={
  "form":{"информация","информационный","информировать","информирование","информативный"},
  "mod":{"модель","моделировать","моделирование","модельный"}
}
LT={
  "form":{"informare","informatio","informo","informatus"},
  "mod":{"modulus","modulor","modulari"}
}
def run(w,base,repo,ru,baseline=False):
    tag=".baseline" if baseline else ""
    if digest(base)!=BASE_LOCK:raise ValueError("archive anchor changed")
    cfg={q["id"]:q for q in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if q["language"]=="ru"}
    c=json.loads((w/"russian-vasmer-classical-frequency-receipt.json").read_text())
    r=gzip.decompress((w/"russian-vasmer-classical-frequency-profiles.jsonl.gz").read_bytes())
    if sha256(r).hexdigest()!=c["output_sha256"]:raise ValueError("exact incumbent evidence altered")
    incumbent={z["model"]:z for z in map(json.loads,r.splitlines()) if z["word"] in {"информация","модель"}}
    if set(incumbent)!=MODELS.keys():raise ValueError("both incumbent identity anchors required")
    f=w/"russian-subtitle-exact-scoped-frequency-floors-receipt.json"
    if not baseline and f.exists():
        sr=json.loads(f.read_text())
        bb=gzip.decompress((w/"russian-subtitle-exact-scoped-frequency-floors.jsonl.gz").read_bytes())
        if sha256(bb).hexdigest()!=sr["output_sha256"]:raise ValueError("verified stronger source floor changed")
        for q in map(json.loads,bb.splitlines()):
            u=incumbent[q["model"]]
            if q["scope"]!=u["scope"] or q["lexeme"]!=u["lexeme"] or q["sense"]!=u["sense"] or q["prior_F"]!=u["F"]:
                raise ValueError("new source floor joins different lexical identity")
            incumbent[q["model"]]=q
    anchored=defaultdict(set)
    for m,(_old,kind,pattern) in MODELS.items():
        for s in NAT[kind]:anchored["ru",norm(s)].add(m)
        for s in LT[kind]:anchored["la",norm(s)].add(m)
    nd,dictionary=scan("ru",ru,PIN,443260,dict(anchored))
    available=defaultdict(set)
    with sql(base) as db:
        for f,word in db.execute("SELECT family,word FROM archival_diagnostic WHERE language='ru'"):
            available[f].add(norm(word))
    views=defaultdict(list)
    for (m,word,pos),loc in sorted(dictionary.items()):
        if word!=MODELS[m][0]:
            views[m,norm(word)].append(dict(pos=pos,scope_slots=loc))
    guessed=defaultdict(list); distinct=defaultdict(set)
    for m,(base_word,fam,pattern) in MODELS.items():
        for key,k in cfg.items():
            p=repo/"frequency lists"/key
            if digest(p)!=k["sha256"]:raise ValueError("approved frequency release drift")
            dat=json.loads(p.read_text())
            for rank,o in dat.items():
                (word,value),=o.items()
                if re.search(pattern,norm(word)) or (m,norm(word)) in views:
                    guessed[m,broad(word)].append([key,rank,word,value])
                    distinct[m].add(norm(word))
    out=[];status=Counter()
    for m,(old,f,_) in MODELS.items():
        candidates={word for (model,word) in views if model==m}|distinct[m]
        for word in sorted(candidates):
            if word==old:continue
            matching=guessed[m,broad(word)]
            ag={s:[x for x in matching if x[0]==s] for s in cfg}
            obs=[dict(source=s,ipm=[0,sum(x[3] for x in vals)] if vals else [0,None]) for s,vals in ag.items()]
            F,_=recalc(obs,cfg);floor=incumbent[m]["F"][0]
            exact_loci=views[m,norm(word)]
            present=word in available[f"et11:family:{f}"]
            gate=("archive_scope_not_external" if present else
                  "typed_dictionary_route_and_observed_spelling_envelope" if exact_loci else "surface_only_lead_not_a_lexeme_claim")
            status[m,gate]+=1
            if not present and exact_loci:
                status[m,"captured_typed_outside_candidate_strictly_weaker" if F[1]<floor else "captured_typed_outside_candidate_unresolved"]+=1
            out.append(dict(model=m,word=word,language="ru",recorded=exact_loci,scope_gate=gate,
                normalized_family_archived=present,source_spelling_rows=ag,bounded_F=F,incumbent_floor=floor,
                can_overtake_without_more_source_evidence=F[1]>=floor,model_pool_closed=False,
                exact_lexical_identity_certified=False,new_normative_membership=False))
    r=dict(pinned_Russian_dictionary_lines=nd,pinned_frequency_sources=len(cfg),scope_counts=[[m,x,n] for (m,x),n in sorted(status.items())],
       routes_with_authoritative_individual_classification_completed=0,missing_source_counts_filled_with_zero=0,
       complete_global_candidate_inventories=0,source_pin=PIN,
       output_sha256=dump(w/f"russian-two-outside-model-frontiers{tag}.jsonl.gz",out),production_changed=False)
    (w/f"russian-two-outside-model-frontiers{tag}-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo","ru"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--baseline",action="store_true")
    a=p.parse_args();run(a.work,a.base,a.repo,a.ru,a.baseline)

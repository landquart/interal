"""Independently replay the publisher's full Russian subtitle lexeme aggregation."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,as_completed
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
from importlib.metadata import version
import gzip,json
from pathlib import Path
from inventory_model_frequency_scopes import dump,digest
import pymorphy3,pymorphy3_dicts_ru

PINS=("32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30","2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733")
WORDS={
 "информация":("информацию","информацией","информация","информациями"),
 "модель":("моделью","моделей","моделями","моделях","моделям","модель"),
 "моделировка":(),"модельерша":(),"информативно":(),"информационный":(),
 "информационно-аналитический":(),"информатик":(),"дезинформирование":()
}
ALLOWED=set("информацию информацией моделью моделей моделями моделях моделям".split())
def init():
    global MORPH
    MORPH=pymorphy3.MorphAnalyzer(lang="ru")
def alpha(w):return bool(w) and len(w)<=45 and w.isalpha()
def work(rows):
    counts=Counter(); micros=Counter();changed=0;anchors=[]
    for word,count in rows:
        p=MORPH.parse(word); lemma=p[0].normal_form
        if not alpha(lemma):lemma=word
        counts[lemma]+=count;changed+=int(lemma!=word)
        micros[lemma]+=(2*count*10**12+152944432)//(2*152944432)
        if word in SINGLE:
            anchors.append(dict(s=word,count=count,converted=lemma,strict_known=MORPH.word_is_known(word,strict=True),
              dictionary_readings=[[r.normal_form,str(r.tag.POS)] for r in p if r.is_known],
              reviewed_nontrivial_noun_form=word in ALLOWED))
    return counts,micros,changed,anchors
SINGLE={w for q in WORDS.values() for w in q}
def rounded(n,d):return (Decimal(n)*1_000_000/d).quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)

def run(w,raw,approved,workers,snapshot):
    if (digest(raw),digest(approved))!=PINS:raise ValueError("approved frequency or publisher raw source changed")
    if version("pymorphy3")!="2.0.6" or version("pymorphy3-dicts-ru")!="2.4.417150.4580142":
        raise ValueError("expected historically available pinned converter")
    src=defaultdict0();n=0;allcnt=0;no=0;np=0
    for line in raw.open(encoding="utf8"):
        word,cnt=line.rstrip("\n").rsplit(maxsplit=1);n+=1;cnt=int(cnt);allcnt+=cnt
        word=word.lower().strip()
        if not alpha(word):no+=cnt;np+=1;continue
        if word in src:raise ValueError("input raw duplicated after normalization")
        src[word]=cnt
    if (n,allcnt,np,no)!=(1423050,154661944,198581,1717512):raise ValueError("historical alpha gate not reproduced")
    a=list(src.items());blk=12000
    batches=[a[i:i+blk] for i in range(0,len(a),blk)];controls=Counter();micros_total=Counter();matched=0;anchors=[]
    snapshot.mkdir(parents=True,exist_ok=True)
    cached={}
    for k,lane in enumerate(batches):
        f=snapshot/(str(k)+".json.gz")
        if f.exists():
            q=json.loads(gzip.decompress(f.read_bytes()))
            if "micros" not in q or q["source_count"]!=sum(v for s,v in lane):raise ValueError("checkpoint no longer same input")
            cached[k]=q
    with ProcessPoolExecutor(max_workers=workers,initializer=init) as exe:
        futures={exe.submit(work,part):i for i,part in enumerate(batches) if i not in cached}
        for j,x in enumerate(as_completed(futures),1):
            i=futures[x]; counts,micros,changed,y=x.result()
            q=dict(source_count=sum(v for s,v in batches[i]),counts=counts,micros=micros,changed=changed,anchors=y)
            f=snapshot/(str(i)+".json.gz");tmp=snapshot/(str(i)+".pending")
            tmp.write_bytes(gzip.compress(json.dumps(q,ensure_ascii=False,separators=(",",":")).encode(),compresslevel=2,mtime=0));tmp.replace(f)
            cached[i]=q
            if j%5==0 or j==len(futures):print("Russia full",j+len(batches)-len(futures),"/",len(batches),flush=True)
    for i,q in sorted(cached.items()):
        controls.update(q["counts"]);micros_total.update(q["micros"]);matched+=q["changed"];anchors.extend(q["anchors"])
    mass=sum(controls.values())
    if mass!=152944432 or len(a)!=1224469:raise ValueError("historical retained token total changed")
    frozen={wd:value for row in json.loads(approved.read_text(),parse_float=Decimal).values() for wd,value in row.items()}
    exact=sum(rounded(controls[k],mass)==v for k,v in frozen.items() if k in controls)
    exact_micros=sum(Decimal(micros_total[k])/10**6==v for k,v in frozen.items() if k in micros_total)
    residual=[dict(word=k,approved_IPM=str(v),replayed_IPM=str(Decimal(micros_total[k])/10**6)) for k,v in frozen.items() if Decimal(micros_total[k])/10**6!=v]
    scopes=[]
    for lemma,can in sorted(WORDS.items()):
        approved_ipm=frozen.get(lemma); observed=rounded(controls[lemma],mass); ordinary=[]
        for x in anchors:
            if x["s"] not in can or x["converted"]!=lemma or not x["strict_known"] or not x["reviewed_nontrivial_noun_form"]:continue
            if set(tuple(y) for y in x["dictionary_readings"])!={(lemma,"NOUN")}:continue
            ordinary.append(x)
        kept=sum(q["count"] for q in ordinary)
        kept_micros=sum((2*q["count"]*10**12+mass)//(2*mass) for q in ordinary)
        # Report candidate exact-form evidence only until the independent locked-source comparison has been reviewed.
        scopes.append(dict(lemma=lemma,restored_raw_lemma_count=controls[lemma],converted_IPM=str(observed),
            approved_IPM=None if approved_ipm is None else str(approved_ipm),
            matches_literal_normalized_approved_entry=observed==approved_ipm,
            sum_per_wordform_IPM_rounding=str(Decimal(micros_total[lemma])/10**6),
            sum_per_wordform_rounding_reproduces_approved_entry=Decimal(micros_total[lemma])/10**6==approved_ipm,reviewed_unambiguous_inflected_noun_forms=ordinary,
            conservative_scope_lower_candidate_IPM=str(rounded(kept,mass)) if kept else None,
            candidate_lower_using_reproduced_rounding=str(Decimal(kept_micros)/10**6) if kept else None,
            normative_membership_changed=False,approved_frequency_changed=False))
    out=dict(historical_wordforms=1423050,retained_alpha_wordforms=len(a),total_original_retained_tokens=mass,
        approved_lexical_profiles=len(frozen),generated_lemma_vocabulary=len(controls),changed_wordforms=matched,
        exact_approved_lemma_IPM_matches=exact,exact_approved_lemma_per_form_IPM_matches=exact_micros,
        exact_source_lock_proof_complete=max(exact,exact_micros)==len(frozen),
        exact_rounding_residual_rows=residual,
        source_original_sha256=PINS[0],approved_source_sha256=PINS[1],
        pinned_open_corpora_words_sha256=digest(Path(pymorphy3_dicts_ru.get_path())/"words.dawg"),
        candidate_scoped_observations=scopes,separate_sense_IPM_assigned=False,production_changed=False)
    (w/"russian-subtitle-full-pymorphy-source-replay-receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(out,flush=True)
def defaultdict0():return {}
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","raw","approved","snapshot"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--workers",type=int,default=4)
    a=p.parse_args();run(a.work,a.raw,a.approved,a.workers,a.snapshot)

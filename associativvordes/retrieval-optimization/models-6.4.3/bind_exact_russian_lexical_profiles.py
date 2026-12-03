"""Bind three literal Russian noun rows and one explicitly reviewed е/ё variant."""
from argparse import ArgumentParser
from collections import Counter
import gzip,json
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm,read_rows
from review_frequency_model_frontier import recalc

R={
 "178":("окуляр","окуляр","The ordinary Russian optical noun; other sense uses belong to the same entry."),
 "4268":("финал","финал","The ordinary Russian noun for the final part or competition final."),
 "723":("аудитор","аудитор","The ordinary agent noun. Counts refer to the article, not one specialized reading."),
 "3394":("курьёз","курьез","The literal corpus form курьез is the unmarked-ё spelling of this one independently reviewed ordinary noun, not a general ё/е mapping rule."),
}
def run(work,base,repo,raw):
    if digest(base)!=BASE_LOCK:raise ValueError("scope history changed")
    xx=gzip.decompress((work/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    pin=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(xx).hexdigest()!=pin["reviewed_bindings_sha256"]:raise ValueError("model proof input changed")
    by={r["scope"].rsplit(":",1)[-1]:r for r in map(json.loads,xx.splitlines()) if r["language"]=="ru"}
    loc={}
    for k,source in SOURCES.items():
        p=raw/(source["stem"]+".tsv.xz")
        if digest(p)!=source["sha256"]:raise ValueError("approved original counts changed")
        rs,count=read_rows(p,{w for v in R.values() for w in v[:2]})
        loc["ru/"+source["approved"]]=(source,rs)
    conf={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    out=[];stats=Counter()
    with sql(base) as d:
        for i,(w,k,reason) in sorted(R.items()):
            q=by[i]
            if q["word"]!=w or q["authority"]!="exact_confirmed_archive_scope" or not q["documented_model"]:
                raise ValueError("frequency target no longer same proven lexeme")
            a,=d.execute("SELECT payload FROM spelling_frequency WHERE language='ru' AND word=? AND mode='exact'",(w,)).fetchone()
            obs=[]; locators={}
            for n in json.loads(a)["observations"]:
                src=n["source"];lo=0;hi=n["upper_IPM"] if not any(z["match"]!="exact" for z in n["hits"]) else None
                if src in loc:
                    cfg,rs=loc[src];t=rs[k]
                    t2=rs[w] if w!=k else []
                    if not t or t2 or any(r[1]!=cfg["tags"]["noun"] for r in t):
                        raise ValueError("same form is no longer a standalone noun in this corpus entry")
                    actual=rounded_ipm(sum(z[2] for z in t),cfg["denominator"])
                    selected=[z for z in n["hits"] if z["spelling"]==k]
                    if len(selected)!=1 or abs(float(actual)-selected[0]["ipm"])>1e-9:
                        raise ValueError("native POS records diverge from frozen IPM")
                    lo=hi=float(actual)
                    locators[src]=dict(published_lemma=k,archive_lemma=w,result_raw_values=t,accepted_IPM=lo)
                    stats[src]+=1
                obs.append(dict(source=src,ipm=[lo,hi]))
            f,ipm=recalc(obs,conf)
            assert f[0]>0
            ref="https://gramota.ru/poisk?mode=slovari&query="+quote(w)
            if i=="3394":ref="https://lexicography.online/etymology/"+quote(w[0])+"/"+quote(w)
            out.append(dict(scope=q["scope"],family=q["family"],language="ru",word=w,lexeme=q["lexeme"],sense=q["sense"],
                first_component=q["documented_first_component"],model=q["documented_model"],dictionary=ref,reason=reason,
                ipm_by_source=obs,attested_loci=locators,F=f,weighted_ipm=ipm,not_counted_for_one_sense=True,
                representative=None))
    r=dict(exact_lexeme_frequency_scopes=len(out),source_scopes=dict(stats),explicit_letter_variant_scopes=1,
           output_sha256=dump(work/"exact-russian-lexeme-frequency-profiles.jsonl.gz",out),
           unrelated_russian_ye_yo_homographs_not_combined=True,production_changed=False)
    (work/"exact-russian-lexeme-frequency-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo","raw"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo,a.raw)

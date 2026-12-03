"""Apply exactly reproduced scoped subtitle contributions; keep all residual rows unresolved."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import digest,dump
from review_frequency_model_frontier import recalc

SID="ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json"
SCOPED={"информация":("4483","информацией"),"модель":("7687","моделью")}
def run(w,repo):
    a=json.loads((w/"russian-subtitle-full-pymorphy-source-replay-receipt.json").read_text())
    if (a["approved_lexical_profiles"],a["exact_approved_lemma_per_form_IPM_matches"],a["total_original_retained_tokens"])!=(496976,496964,152944432):
        raise ValueError("original subtype normalization does not reproduce the expected closed scopes")
    residual=a["exact_rounding_residual_rows"]
    if len(residual)!=12 or set(x["word"] for x in residual)&SCOPED.keys():
        raise ValueError("subtype mismatch contaminates a nominated noun")
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SID)!=a["approved_source_sha256"] or a["approved_source_sha256"]!=cfg[SID]["sha256"]:
        raise ValueError("not the locked subtitle profile")
    c=json.loads((w/"russian-vasmer-classical-frequency-receipt.json").read_text())
    b=gzip.decompress((w/"russian-vasmer-classical-frequency-profiles.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=c["output_sha256"]:raise ValueError("exact archived Russian proof does not match the source receipt")
    base={p["word"]:p for p in map(json.loads,b.splitlines()) if p["word"] in SCOPED}
    result=[]
    for x in a["candidate_scoped_observations"]:
        w0=x["lemma"]
        if w0 not in SCOPED:continue
        r=base[w0]; i,form=SCOPED[w0];o,=[z for z in r["ipm_by_source"] if z["source"]==SID]
        m,=[v for v in x["reviewed_unambiguous_inflected_noun_forms"] if v["s"]==form]
        if r["scope"].split(":")[-1]!=i or not x["sum_per_wordform_rounding_reproduces_approved_entry"] or o["ipm"][1]!=float(x["approved_IPM"]) or not m["strict_known"] or set(tuple(u) for u in m["dictionary_readings"])!={(w0,"NOUN")}:
            raise ValueError("noun form does not project to the exact approved lexical scope")
        # Retain only the independently documented instrumental singular.
        # Do not allocate the other spelling forms, corpus sentences, or senses.
        d=a["total_original_retained_tokens"]
        micro=(2*m["count"]*10**12+d)//(2*d)
        low=micro/10**6
        if not 0<low<=o["ipm"][1]:raise ValueError("independent noun lower inconsistent with frozen upper")
        obs=[dict(source=z["source"],ipm=[low,z["ipm"][1]] if z["source"]==SID else z["ipm"]) for z in r["ipm_by_source"]]
        f,ipm=recalc(obs,cfg)
        if f[0]<=r["F"][0]:raise ValueError("verified source evidence did not derive a stronger conservative lower")
        result.append(dict(scope=r["scope"],family=r["family"],language="ru",word=w0,lexeme=r["lexeme"],sense=r["sense"],
            first_component=r["first_component"],model=r["model"],F=f,prior_F=r["F"],
            selected_unambiguous_instrumental_singular=m,raw_subtitle_lower_IPM=low,ipm_by_source=obs,weighted_ipm=ipm,
            dictionary="https://opencorpora.org/",source_profile_edited=False,frequency_applies_to_single_sense=False,representative=None))
    r=dict(scopes=len(result),nominal_selected_forms={x["word"]:x["selected_unambiguous_instrumental_singular"]["s"] for x in result},
        archive_floors_improved=True,residual_other_lemma_spellings=len(residual),global_subtitle_exactness_claimed=False,
        output_sha256=dump(w/"russian-subtitle-exact-scoped-frequency-floors.jsonl.gz",result),production_changed=False)
    (w/"russian-subtitle-exact-scoped-frequency-floors-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print([(x["word"],x["raw_subtitle_lower_IPM"],x["F"]) for x in result],flush=True)
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)

"""Transfer strictly adjacent Italian context counts through exact subtitle lookup preimages."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from decimal import Decimal,ROUND_DOWN
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc
import reconstruct_hermit_lookup_pipeline as reconstruction

SID="it/hermit_2018_it_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json"
SCOPE={
 "modello":("7673",{"modelli"},"case-preserved plural directly after an unambiguous plural article/determiner"),
 "processo":("2518",{"processi"},"case-preserved plural directly after an unambiguous plural article/determiner"),
 "nazionale":("7988",{"nazionale","nazionali"},"case-preserved postnominal adjective after a separately expressed preselected noun")
}
def run(w,base,repo,pkg,wheel,src):
    if digest(base)!=BASE_LOCK:raise ValueError("same original archive identity required")
    src_report=json.loads((w/"opus2018-it-exact-case-context-receipt.json").read_text())
    controls=src_report["independent_spelling_controls"]
    if (not src_report["matched_all_candidate_controls"] or src_report["full_crc_verified_unique_films"]!=55829 or
       len(controls)!=18 or any(a!=b for a,b in controls.values()) or
       src_report["pinned_original_identity"]!='"20019716cde68cbbfc081e23feb36e66"'):
        raise ValueError("OPUS raw XML source controls differ; no frequency transfer")
    lock=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]["2018-it"]
    reconstruction.TRACK["it"].update(set(SCOPE)|{form for x in SCOPE.values() for form in x[1]})
    r=reconstruction.go("it","2018",pkg,wheel,src,repo,lock)
    if r["source"]!=SID or not r["byte_identical_uncleaned"]:raise ValueError("published Italian lookup not exactly reproduced")
    frq={q["id"]:q for q in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    x=json.loads((w/"it-treccani-priority-early-formations-receipt.json").read_text())
    raw=gzip.decompress((w/"it-treccani-priority-early-formations.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=x["output_sha256"]:raise ValueError("model scope archive witness changed")
    it={q["word"]:q for q in map(json.loads,raw.splitlines()) if q["word"] in SCOPE}
    out=[]
    with sql(base) as db:
        for word,(i,forms,proof) in sorted(SCOPE.items()):
            q=it[word]; h=r["heads"][word]; ni=src_report["case_preserving_strict_adjacent_loci"]
            if q["archive_id"]!=f"et11:membership:{i}" or h["historical_intermediate"][-1]!=h["approved_cleaned"][-1]:
                raise ValueError("neighboring language scope or final normalization does not match")
            m={w:n for _,w,n in h["original_contributors"]}
            if not forms<=m.keys() or not all(0<ni[s]<=m[s] for s in forms):
                raise ValueError("scoped context was not a subset of the frozen lemma preimage")
            n=sum(ni[s] for s in forms)
            # Round lower bound down; this is a subset, not a point estimate.
            lower=float((Decimal(n)*1_000_000/r["original_actual_denominator"]).quantize(Decimal(".000001"),rounding=ROUND_DOWN))
            old,=db.execute("SELECT payload FROM spelling_frequency WHERE language='it' AND word=? AND mode='exact'",(word,)).fetchone()
            obs=[]
            for z in json.loads(old)["observations"]:
                s=z["source"];lo=0;hi=z["upper_IPM"] if not any(t["match"]!="exact" for t in z["hits"]) else None
                if s==SID:
                    lo=lower
                    exact=[t["ipm"] for t in z["hits"] if t["match"]=="exact" and t["spelling"]==word]
                    if h["approved_cleaned"][-1] not in exact or (hi is not None and hi<lo):
                        raise ValueError("typed noun/adjective lower must be contained in original source")
                obs.append(dict(source=s,ipm=[lo,hi]))
            f,ipm=recalc(obs,frq)
            if f[0]<=0:raise ValueError("documentary context failed to support a real lexical lower bound")
            out.append(dict(scope=q["archive_id"],language="it",family=q["family"],word=word,lexeme=q["lexeme"],sense=q["sense"],
                first_component=q["first_component"],model=q["stable_model"],F=f,weighted_ipm=ipm,ipm_by_source=obs,
                dictionary=q["reference"][0],source_scoped_forms={s:ni[s] for s in forms},controlled_context_proof=proof,
                input_source_denominator=r["original_actual_denominator"],original_unambiguous_context_lower_IPM=lower,
                no_sense_frequency_claim=True,representative=None,production_changed=False))
    rec=dict(scoped_Italian_lexeme_frequency_floors=len(out),historical_source_complete_title_controls=len(controls),
        uncleaned_vocabulary_reproduced_exactly=r["byte_identical_uncleaned"],model_pool_closures=0,
        output_sha256=dump(w/"italian-2018-validated-context-frequency-lanes.jsonl.gz",out),production_changed=False)
    (w/"italian-2018-validated-context-frequency-lanes-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print([(q["word"],q["source_scoped_forms"],q["F"]) for q in out],flush=True)
    print(rec,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for z in ("work","base","repo","pkg","wheel","src"):p.add_argument("--"+z,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo,a.pkg,a.wheel,a.src)

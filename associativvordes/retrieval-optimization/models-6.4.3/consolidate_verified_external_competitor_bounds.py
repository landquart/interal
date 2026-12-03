"""Certify two source-bounded challenger exclusions without declaring complete inventories."""
from argparse import ArgumentParser
import gzip,json
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import dump
from review_frequency_model_frontier import recalc

Q=lambda k:json.loads(k.read_text())
def read(w,f,h):
    x=gzip.decompress((w/f).read_bytes())
    if sha256(x).hexdigest()!=h:raise ValueError("exact replay changed")
    return list(map(json.loads,x.splitlines()))
def run(w,repo):
    mid=Q(w/"hermit-lookup-final-filter-provenance-receipt.json")
    docs=read(w,"hermit-lookup-final-filter-provenance.jsonl.gz",mid["output_sha256"])
    es=Q(w/"stanza-es-contributors-full-june2026-all-receipt.json")
    if not es["byte_identical_to_locked_approved_file"] or es["all_wordform_contributor_rows"]!=101981:
        raise ValueError("Stanza not completely proven")
    cfg={r["id"]:r for r in Q(repo/"frequency-stage-4.7/source-lock.json")["sources"]}
    old=Q(w/"model-frequency-frontier-priorities-receipt.json")
    incumbent={r["model"]:r["verified_positive_F_floor"] for r in read(w,"model-frequency-frontier-priorities.jsonl.gz",old["output_sha256"])}
    out=[]
    opts={
      "es":("audicionar","es-audicionar-original-wordform-envelope-receipt.json"),
      "it":("radioaudizione","it-radioaudizione-source-receipt.json"),
    }
    for l,(word,file) in opts.items():
        two=[x for x in docs if x["language"]==l]
        if len(two)!=2 or not all(x["byte_identical_uncleaned"] for x in two):
            raise ValueError("subtitle lineage remains incomplete")
        model=f"stage643:model:aud:{l}:latin-pivot:auditio"
        witness=Q(w/file)
        if l=="it":
            no=all(x["heads"][word]["approved_cleaned"] is None and x["heads"][word]["historical_intermediate"] is None
                 and not x["heads"][word]["original_contributors"] for x in two)
            if not no or not all(not x["approved_prefix_matches"] and x["matched"] is None for x in witness["subtitle_proof"].values()):
                raise ValueError("Italian verified source absence changed")
            v=float(witness["reconciled_approved_itwac_spelling_ipm"])
            obs=[dict(source=s,ipm=[0,v] if r["category"]=="web" else [0,0])
                 for s,r in cfg.items() if r["language"]==l]
            why="Literal documented wordform/lookup preimage absent in both exact reconstructed full subtitle releases; original Italian web spelling is bounded by the frozen IPM."
        else:
            data=witness["matching_source_ledgers"]
            if es["reviewed_heads"][word]["tracked_contributions"]!=0:raise ValueError("Stanza absence cause changed")
            for x in two:
                t=x["heads"][word]
                if t["approved_cleaned"][-1]!=t["historical_intermediate"][-1] or t["approved_cleaned"][-1]!=t["replayed_ipm"]:
                    raise ValueError("changed lexical target frequency")
                # The exact lookup preimage of the approved spelling (the infinitive) is
                # contained in the deliberately enlarged archival spelling envelope.
                if sum(q[2] for q in t["original_contributors"]) > data[x["source"]]["max_regular_wordform_tokens"]:
                    raise ValueError("the original source envelope omitted documented contributors")
            sid="es/es_wordlist.lemmatized_stanza_ipm6.json"
            obs=[]
            for s,r in cfg.items():
                if r["language"]!=l:continue
                e=data[s]; ipm,lo=0,0
                if s==sid:
                    ipm=e["max_regular_wordform_tokens"]*1_000_000/972972054
                elif r["category"]=="subtitles":
                    origin=next(x for x in two if x["source"]==s)
                    # One uses the conservative observed original denominator rather than
                    # dropping all unmatched/highly ambiguous raw forms.
                    ipm=e["max_regular_wordform_tokens"]*1_000_000/origin["original_actual_denominator"]
                else:
                    ipm=e["approved_spelling_IPM"]
                    if e["positive_verb_IPM_allocated"]:lo=ipm
                obs.append(dict(source=s,ipm=[lo,ipm]))
            why="Exact source transformations and deliberately broad original Spanish regular spelling envelope, including ambiguous plural wordforms; the separate LIFCACH noun row supplies at most a spelling bound."
        F,_=recalc(obs,cfg)
        if F[1]>=incumbent[model]:raise ValueError("challenger remains competitive")
        out.append(dict(word=word,model=model,language=l,proof_scope="observed_exact_source_lexical_envelope",
                    F=F,incumbent_floor=incumbent[model],bounded_sources=obs,
                    controls=why,new_membership=False,worldwide_candidate_inventory_closed=False,
                    representative_selected=False))
    receipt=dict(external_candidates_strictly_below_current_incumbent=len(out),global_representatives=0,
              changed_production=False,output_sha256=dump(w/"verified-external-competitor-source-bounds.jsonl.gz",out))
    (w/"verified-external-competitor-source-bounds-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(out,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--repo",type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)

"""Distinguish dictionary-attested inflection from hypothetical OCR and compounds."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import gzip,json
import pymorphy3
from inventory_model_frequency_scopes import dump

PKG={"pymorphy3":"2.0.6","pymorphy3-dicts-ru":"2.4.417150.4580142"}
INFLECTED=frozenset({"VERB","PRTF","PRTS","GRND","ADJS","COMP"})
# Attested usage as an adverb can coexist with the dictionary's short adjective parse.
ADVERB_ALTERNATIVES={"информативно","информационно"}
def run(w,baseline=False):
    tag=".baseline" if baseline else ""
    if any(version(k)!=v for k,v in PKG.items()):raise ValueError("unlocked independent morphology version")
    raw=gzip.decompress((w/f"russian-two-outside-model-frontiers{tag}.jsonl.gz").read_bytes())
    pin=json.loads((w/f"russian-two-outside-model-frontiers{tag}-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["output_sha256"]:raise ValueError("surface packet changed")
    m=pymorphy3.MorphAnalyzer(lang="ru")
    if m.dictionary.meta["source_revision"]!="417150":raise ValueError("reference morphology changed")
    out=[];t=Counter()
    for x in map(json.loads,raw.splitlines()):
        if not x["can_overtake_without_more_source_evidence"] or x["scope_gate"]!="surface_only_lead_not_a_lexeme_claim":continue
        w0=x["word"];par=m.parse(w0)
        known=m.word_is_known(w0,strict=True)
        explicit=[r for r in par if r.is_known and r.methods_stack[0][0].__class__.__name__=="DictionaryAnalyzer"]
        form=[]
        for p in par:
            form.append(dict(lemma=p.normal_form,POS=p.tag.POS,tag=str(p.tag),dictionary_backed=p in explicit))
        if "-" in w0:stage="compound_or_compound_inflection_needs_lexical_verification"
        elif w0 in ADVERB_ALTERNATIVES:stage="possible_independent_adverb_not_excluded_by_short_adjective_parse"
        elif known and explicit and all(p.normal_form!=w0 for p in explicit):
            stage="reference_inflection_of_existing_head_no_separate_head_yet_documented"
        elif known and any(p.normal_form==w0 and p.tag.POS not in INFLECTED for p in explicit):
            stage="known_dictionary_lemma_needs_exact_derivational_history"
        elif not known and any(p.normal_form==w0 and p.tag.POS in {"NOUN","INFN","ADVB"} for p in par):
            stage="unverified_standalone_spelling_heuristic_not_lexical_evidence"
        else:stage="uncertain_surface_needs_exact_documentary_review"
        t[stage]+=1
        out.append(dict(word=w0,model=x["model"],dictionary_known_exact_letters=known,
            uncertainty_class=stage,reference_forms=form,original_spelling_F_upper=x["bounded_F"][1],
            original_incumbent_F_lower=x["incumbent_floor"],source_frequency_unchanged=True,
            new_normative_model_membership=False,not_a_global_lexical_absence_decision=True))
    r=dict(independent_dictionary_versions=PKG,reference_corpus_revision=m.dictionary.meta["corpus_revision"],
           competitive_unknown_surface_spellings=len(out),status_counts=dict(t),
           claim_absence_as_zero=False,global_lexeme_exclusion_applied=False,
           output_sha256=dump(w/"russian-outside-surface-morphology-triage.jsonl.gz",out),production_changed=False)
    (w/"russian-outside-surface-morphology-triage-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--baseline",action="store_true")
    a=p.parse_args();run(a.work,a.baseline)

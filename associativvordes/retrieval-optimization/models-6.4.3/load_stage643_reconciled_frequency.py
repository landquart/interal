"""Consume only the reproducible Russian lexical-frequency packet, opt in."""
from hashlib import sha256
from pathlib import Path
import json
import math
from load_stage643_reconciled_development import OVERLAY_PIN

LOCK = "a13d9036ba2acdc4c1755c522a0606827a07b0f9f13a50edcccd5d7a46024981"
SCOPES = frozenset(f"et11:membership:{n}" for n in (3582,4270,5434,10584))
SOURCES = frozenset(("ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json",
    "ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json"))

def load_lexical_frequencies(packet, bindings, already_bound):
    if not bindings:
        raise ValueError("Russian frequencies require the validated development overlay")
    raw=Path(packet).read_bytes()
    if sha256(raw).hexdigest()!=LOCK:
        raise ValueError("Russian lexical frequency packet digest changed")
    p=json.loads(raw)
    if p["input_overlay_sha256"]!=OVERLAY_PIN or p["frequency_working_registry_changed"] or p["global_representative_certified"] or p["production_changed"]:
        raise ValueError("Russian lexical frequency packet authority drift")
    out={}
    for q in p["records"]:
        i=q["scope"]
        if i not in SCOPES or i in already_bound or i in out or i not in bindings:
            raise ValueError("Russian lexical frequency outside new development bindings")
        m=bindings[i]
        if (not q["frequency_is_lemma_not_specific_sense"] or not q["working_only"] or not m["development_only"]
            or q["language"]!="ru" or any(q[key]!=m[key] for key in ("language","word","family","lexeme","sense"))
            or (q["model"],q["first_component"])!=(m["documented_model"],m["documented_first_component"])):
            raise ValueError("Russian lexical frequency identity drift")
        lo,hi=q["F"]
        if not (math.isfinite(lo) and math.isfinite(hi) and 0<lo<=hi<=min(100,m["spelling_upper_F"]+1e-8)):
            raise ValueError("Russian lexical frequency incompatible with archived spelling bound")
        sources={s["source"] for s in q["typed_corpus_counts"]}
        if not sources or not sources<=SOURCES or len(sources)!=len(q["typed_corpus_counts"]):
            raise ValueError("Russian lexical frequency lacks unique corpus evidence")
        out[i]=[lo,hi]
    if out.keys()!=SCOPES or len(out)!=p["russian_lexical_intervals"]:
        raise ValueError("Russian lexical frequency scope loss")
    return out

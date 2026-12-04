"""Consume digest-approved incremental lexical frequencies; no sense allocation."""
import json,math
from hashlib import sha256
from pathlib import Path
from recover_corpes_original_lemma_pos import SID

APPROVED = {
 "d1cacaec64357a03557b3783eeb5ec759b7c2e06ad71b45ec1da0389d7c78c76": {
   "et11:membership:12647":"adj","et11:membership:4448":"adj",
   "et11:membership:5307":"adj","et11:membership:5769":"noun",
 }
}
LOCKS=frozenset({"cea048d546535de31fc656d29d182445ef7405b4aa70837a3bffaa2946d5e201",
                 "5667f97aba7d2d57ebab947c386b7bc803336b98f07eff9ee41168838c5b428b"})

def load_frequency_batches(paths, formation_bindings, already_bound):
    if not paths:return {}
    if not formation_bindings:raise ValueError("reviewed frequencies require validated development model packets")
    result={}
    for path in paths:
        raw=Path(path).read_bytes(); lock=APPROVED.get(sha256(raw).hexdigest())
        if lock is None:raise ValueError("reviewed frequency packet not checksum-approved")
        p=json.loads(raw)
        if any(p[k] for k in ("production_changed","global_representative_certified","applied_to_experimental_registry")) or set(p["model_packet_pins"].values())!=LOCKS:
            raise ValueError("reviewed frequency authority or model packet drift")
        seen=set()
        for q in p["rows"]:
            i=q["scope"]
            if i not in lock or i in already_bound or i in result or i not in formation_bindings:
                raise ValueError("frequency scope not newly documented or already bound")
            m=formation_bindings[i]
            if (not q["frequency_is_lemma_not_specific_sense"] or not q["working_only"] or not m["development_only"]
                or q["language"]!="es" or q["source"]!=SID or q["lexical_head"]["pos"]!=lock[i]
                or any(q[k]!=m[k] for k in ("language","word","family","lexeme","sense"))
                or (q["model"],q["first_component"])!=(m["documented_model"],m["documented_first_component"])):
                raise ValueError("reviewed frequency scope identity drift")
            lo,hi=q["F"]; ipm=float(q["typed_corpus_ipm"])
            expected=(3/7)*min(100,100*math.log1p(ipm)/math.log(301))
            if not (math.isfinite(ipm) and ipm>0 and math.isfinite(lo) and math.isfinite(hi)
                    and 0<lo<=hi<=min(100,m["spelling_upper_F"]+1e-8)
                    and math.isclose(lo,expected,abs_tol=1e-9,rel_tol=1e-12)):
                raise ValueError("reviewed frequency interval conflicts with provenance or spelling cap")
            if not q["original_loci"] or any(a[1]!={"noun":"N","adj":"A"}[lock[i]] for a in q["original_loci"]):
                raise ValueError("reviewed POS provenance not present")
            result[i]=[lo,hi];seen.add(i)
        if seen!=lock.keys():raise ValueError("reviewed frequency packet scope loss")
    return result

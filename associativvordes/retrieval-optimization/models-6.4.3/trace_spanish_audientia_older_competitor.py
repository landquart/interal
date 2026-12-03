"""Keep a documented historical audientia continuation in the finite search ledger."""
from argparse import ArgumentParser
from pathlib import Path
import json
from inventory_model_frequency_scopes import digest,dump
from replay_raw_ipm_sources import broad
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

KEY="stage643:model:aud:es:latin-pivot:audientia"
ROOT="https://ghcl.ub.edu/diccaxv/dictionary/ViewLema/2758"
HEAD="https://lalengua.es/d/academia-1869/audienciero"
CAND="audienciero"
FORMS={broad(q) for q in ("audienciero","audienciera","audiencieros","audiencieras")}
def run(w,repo):
    a=next(x for x in load(w,"integrated-model-scope-evidence","scope_sha256") if x["scope"]=="et11:membership:696")
    if (a["word"],a["documented_model"],a["language"])!=("audiencia",KEY,"es") or not a["frequency_F"]:
        raise ValueError("known modern corresponding lexical root is not documented")
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    spots={};obs=[]
    for i,r in cfg.items():
        if r["language"]!="es":continue
        p=repo/"frequency lists"/i
        if digest(p)!=r["sha256"]:raise ValueError("approved source changed")
        lit=[[ix,k,v] for ix,x in json.loads(p.read_text()).items() for k,v in x.items() if broad(k) in FORMS]
        if lit:
            upper=sum(x[-1] for x in lit);state="literal_spelling_cluster_found_POS_identity_unresolved"
        elif r["coverage"]=="full":
            upper=0;state="no_literal_record_in_documented_full_source_not_individual_lexeme_0"
        elif r["coverage"]=="truncated":
            upper=r.get("cutoffIpm");state="unknown_outside_truncation_without_positive_original_locus"
        else:
            upper=None;state="absence_from_unverified_or_mixed_catalog_does_not_presume_0"
        spots[i]=[lit,state];obs.append(dict(source=i,ipm=[0,upper]))
    F=recalc(obs,cfg)[0]
    j=dict(word=CAND,language="es",POS="adj",model=KEY,stable_incumbent=a["scope"],documented_modern_F_lower=a["frequency_F"][0],
        record_sources=[HEAD,ROOT],status="old_publisher_head_later_ero_continues_prior_audientia_not_a_modern_membership",
        visible_observations=spots,spelling_bound_only=F,source_frequency_weights_unchanged=True,
        noncompetitive_by_current_proven_ceiling=F[1]<a["frequency_F"][0],
        modern_ordinary_admissibility_not_certified=True,archival_membership_not_added=True,production_changed=False)
    q=dict(exact_named_historical_external_scope=1,search_exhaustive=False,production_changed=False,
        output_sha256=dump(w/"spanish-audientia-historic-competitor.jsonl.gz",[j]))
    (w/"spanish-audientia-historic-competitor-receipt.json").write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(q,j["spelling_bound_only"],j["documented_modern_F_lower"],flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo"):p.add_argument("--"+a,type=Path,required=True)
    q=p.parse_args();run(q.work,q.repo)

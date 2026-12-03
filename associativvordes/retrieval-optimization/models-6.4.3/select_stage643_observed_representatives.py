"""Materialize strict working representatives for the locked observed horizon.

A finite experimental selection can be used as an incumbent. It never certifies
global inventory coverage or changes a membership, source frequency or formula.
Run after new evidence to revoke/recompute; fail closed on source drift.
"""
from pathlib import Path
from hashlib import sha256
import gzip,json
from model_frequency_proof_gate import bounds,select
from collections import defaultdict

NAME="stage643-selected-working-representatives-20261203.json"
ALLOWED={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
SAFE={"base_not_a_contender","ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor","proven_other_first_model","locked_negative_kept_out_of_rank","owner_exact_archived_reading_not_a_derivative_contender"}
def read(w,name,digest):
    raw=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
    if sha256(raw).hexdigest()!=digest:raise ValueError("locked observed frontier input changed: "+name)
    return list(map(json.loads,raw.splitlines()))
def obj(w,name):
    return json.loads((w/name).read_text())
def outside_clear(c,model,floor):
    if c["can_overtake_current_floor"]:return False
    if c["documented_separate_model"] and c["documented_separate_model"]!=model:return True
    if c["every_observed_reading_is_excluded_from_this_model_only"] or c["every_observed_reading_is_grammatical_or_owner_excluded"]:return True
    hi=bounds(c["exact_source_consolidated_F"])[1] if c["exact_source_consolidated_F"] is not None else bounds([0,c["highest_observed_ceiling"]])[1]
    return hi<floor
def build(w):
    packet=obj(w,NAME);pins=packet["source_digests"]
    ranks=read(w,"cross-source-model-frontier-ranking",pins["rank"])
    pri={q["model"]:q for q in read(w,"model-frequency-frontier-priorities",pins["priorities"])}
    reviewed={q["scope"]:q for q in read(w,"integrated-reviewed-bindings",pins["reviewed"])}
    groups={q["model"]:q for q in read(w,"integrated-documented-formation-groups",pins["groups"])}
    if len(ranks)!=len(pri) or len(ranks)!=len(groups) or {q["model"] for q in ranks}!=pri.keys() or pri.keys()!=groups.keys():raise ValueError("missing model")
    newer=obj(w,"stage643-parallel-recovery-checkpoint-20261203.json")
    delta=obj(w,"stage643-independent-editorial-formation-delta-20261203.json")["records"]
    links=obj(w,"membership-documentary-links-20261203.json")
    binding=obj(w,"native-membership-binding-resolution-20261203.json")["records"]
    owner=obj(w,"membership-manual-decisions-20261203.json")
    # Require exact source readings and independently recorded narrower model.
    controls=packet["newer_scope_controls"]
    v=controls[0]
    if v["word"]!="valido" or v["source"]!="https://dle.rae.es/valido" or v["source_excerpt"]!="Del part. de (Del participio de) valer¹." or v["comparative_source"]!="https://dle.rae.es/valor":
        raise ValueError("wrong exact model control")
    if set(v["readings"])!={x["reading"] for x in links if (x["family"],x["language"],x["word"])==("val","es","valido")}:
        raise ValueError("unreviewed valido reading")
    b=controls[1]
    if not any(x["family"]=="et11:family:val" and x["language"]=="es" and x["word"]==b["word"] and x["normalized_form"]==b["normalized_form"] and x["head_ref"]==b["binding_head"] and x["status"]=="editorial_correction_bound" and not x["canonical_membership_created"] for x in binding):
        raise ValueError("superlative identity control drift")
    out=[];subpool=0
    for m in sorted(ranks,key=lambda a:a["model"]):
        k=m["model"];g=groups[k];p=pri[k];floor=m["verified_floor"]
        if len(g["possible_lexemes"])==1 and not g["open_competitors"] and floor>0:subpool+=1
        # A known subpool leader is insufficient: use all archived comparisons
        # and all observed external competitors, then include newer intake.
        if m["working_ranking_status"]!="archive_unique_finite_outside_clear_global_inventory_open" or m["archive_pending"] or m["untriaged_potentially_competitive_outside_spellings"] or not m["observed_outside_candidates"] or len(m["observed_archive_leaders"])!=1 or floor<=0:continue
        if p["verified_positive_F_floor"]!=floor:raise ValueError("incumbent floor drift")
        scope,word=m["observed_archive_leaders"][0];q=reviewed[scope]
        if q["authority"] not in ALLOWED or q.get("owner_derivative_rank_exclusion") or q["role"]=="base" or q["documented_model"]!=k or q["word"]!=word or not q["frequency_F"] or bounds(q["frequency_F"])[0]!=floor:raise ValueError("unproved incumbent")
        archive=p["frontier_candidates_by_reason"]
        if archive.get("may_be_frequency_leader_in_observed_subpool")!=[[scope,word]]:continue
        if any(reason not in SAFE and reason!="may_be_frequency_leader_in_observed_subpool" for reason,values in archive.items() if values):continue
        if not all(outside_clear(c,k,floor) for c in m["observed_outside_candidates"]):continue
        if any(x["stable_model"]==k for x in delta):continue
        # A newer positive spelling is held unless a strict ceiling or an
        # exact documented different formation resolves its comparison.
        if any(x["model"]==k and not x["incumbent_spelling"] and not x["spelling_upper_F"]<floor and not (k==v["model"] and x["word"]==v["word"]) for x in newer["conditional_comparisons"]):continue
        family=m["family"].split(":")[-1]
        if any(x["family"]==family and x["language"]==m["language"] and x["documentary_verdict"]=="support" and not (k==v["model"] and x["word"]==v["word"] and x["reading"] in v["readings"]) and not any(y["model"]==k and y["word"]==x["word"] and (y["incumbent_spelling"] or y["spelling_upper_F"]<floor) for y in newer["conditional_comparisons"]) for x in links):continue
        if any(x["family"]==m["family"] and x["language"]==m["language"] and not (k==b["model"] and x["word"]==b["word"] and x["normalized_form"]==b["normalized_form"]) for x in binding):continue
        if any(x.get("family")==family and x["language"]==m["language"] and (word in x["words"] or x.get("verdict")!="exclude") for x in owner):continue
        # Use the established strict gate with a single proved incumbent and
        # actual observed unresolved external upper bounds. This is explicitly
        # the finite observed scope, not the global source inventory.
        proof=select(k,[dict(scope=scope,lexeme=q["lexeme"],F=q["frequency_F"],model=k,confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=True,excluded=False)],True)
        if proof["representative_scope"]!=scope:raise ValueError("strict selection failed")
        out.append(dict(model=k,family=m["family"],language=m["language"],representative_scope=scope,representative_lexeme=q["lexeme"],representative_sense=q["sense"],word=word,first_component=q["documented_first_component"],F=q["frequency_F"],archive_competitor_count=p["archived_family_language_count"]-1,outside_competitor_count=len(m["observed_outside_candidates"]),status="selected_in_observed_experimental_frontier",global_inventory_certified=False,production_changed=False))
    return out,{"models_examined":len(ranks),"documented_subpool_unique_positive_leaders":subpool,"working_representatives_selected":len(out),"models_without_observed_frontier_selection":len(ranks)-len(out)}
def verify(w):
    packet=obj(w,NAME);out,counts=build(w)
    if out!=packet["records"] or any(packet[k]!=v for k,v in counts.items()):raise ValueError("working representative registry differs from reproducible selection")
    return counts
def apply_to_observed_groups(w):
    """Return all existing model groups with selected working scope attached."""
    verify(w);p=obj(w,NAME);selected={q["model"]:q for q in p["records"]}
    rows=read(w,"integrated-documented-formation-groups",p["source_digests"]["groups"])
    return [{**g,"working_representative":selected.get(g["model"]),"global_representative_certified":False} for g in rows]
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    a=parser.parse_args();w=Path(__file__).parent
    print(json.dumps(verify(w),sort_keys=True))
    if a.out:
        raw="".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in apply_to_observed_groups(w)).encode()
        tmp=a.out.with_suffix(a.out.suffix+".partial");tmp.write_bytes(gzip.compress(raw,mtime=0));tmp.replace(a.out)

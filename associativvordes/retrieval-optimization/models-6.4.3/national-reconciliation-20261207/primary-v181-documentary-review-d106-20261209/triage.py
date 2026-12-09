#!/usr/bin/env python3
"""Check exact frontier joins and produce the compact no-double-count brief."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('frontier','handoff','state-proof','sense-bounds','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'frontier':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e',
'handoff':'46a34e194eeb8ccde88d12d5e71cfb8f826b8b1e0a1125f44684cb3711af8874',
'state_proof':'642623c3511f5df9da633bf33cff5800b4db6005ef897e016666c6a5d9c663b8',
'sense_bounds':'88deb0c21c59576408faa659b560d68c60de0d02bac8b6c3e5ecb26f9cac90ef'}
def load(k,compressed=False):
    data=getattr(a,k).read_bytes()
    if hashlib.sha256(data).hexdigest()!=pins[k]:raise ValueError(k)
    return json.loads(gzip.decompress(data) if compressed else data)
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
f=load('frontier',True); d=load('handoff'); h=load('state_proof')['targets']['state']; b=load('sense_bounds')
src={can([r['family'],r['census_key'],r['source']]):r for r in f}
draft={can(r['archive_exact_key']):r for r in d['scoped_evidence']}
bound={can(k) for k in b['exact_keys']}
pruned=can(h['candidate_exact_key'])
assert len(src)==len(f)==52 and len(draft)==len(d['scoped_evidence'])==22
assert set(draft)<=set(src) and bound<=set(draft) and pruned in src and pruned in draft
assert h['strict_candidate_below_eligible_state_lower'] and not h['alternate_model_scenarios_pruned']
assert not any((d['canonical_changes'],b['canonical_changes'],b['strict_dominance_proved'],d['counted_resolution']))
assert all(src[k]['blocker_category']=='model_registry' and not v['added_to_existing_index'] for k,v in draft.items())
counts=collections.Counter()
rows=[]
for k,r in sorted(src.items()):
    group=r['blocker_category']
    if k in draft:
        next_action='check_admissibility_and_registry_authority_without_reopening_origin'
        if k in bound:next_action='admissibility_and_registry_with_typed_bounds_not_dominance'
        if k==pruned:next_action='historical_scenarios_retained_prune_only_conditional_status_lane'
        group='formation_draft_not_admitted'
    else:
        next_action={'model_registry':'find_specific_missing_historical_pivot_or_registry_authority',
            'deformation_or_clipping':'require_methodology_applied_to_exact_form_before_any_model_change',
            'exact_attestation':'search_independent_exact_sense_only_if_new_source',
            'sense_conflict':'preserve_exact_sense_conflict_without_automated_merge',
            'formation_or_form':'review_only_new_evidence_for_hypotheses_that_change_outcome',
            'no_indexed_review':'hold_unresolved_without_automated_inference'}[group]
    counts[(r['language'],group)]+=1
    rows.append({'scope_key':json.loads(k),'language':r['language'],'route':group,'next_action':next_action,
                 'conditional_status_pruning_only':k==pruned,'canonical_model_bound_here':False,'counts_as_resolved':False})
report={'schema':'interal-stage643-national-post-d106-exact-work-routing/1','pins':pins,'frozen_frontier':len(src),
        'route_counts':[list(k)+[v] for k,v in sorted(counts.items())],
        'no_model_registered':True,'cumulative_v181_documented':d['accepted_v181'],
        'conditional_exact_model_pruning_count':1,'nonoverlap_not_inferred_for_V182':True,'records':rows}
a.output.write_text(can(report)+'\n')

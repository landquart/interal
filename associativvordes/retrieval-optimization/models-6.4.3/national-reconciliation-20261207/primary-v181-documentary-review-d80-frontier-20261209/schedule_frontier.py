"""Rebase the reviewed V181 frontier onto proved full identities and group dependencies."""
import collections as C
import gzip
import json
import pathlib as P
import sys
import validator as v

queue,d1,d2,cumulative,old,ptr,out=sys.argv[1:]
dest=P.Path(out)
dest.mkdir(exist_ok=False)
original={v.indexkey(x):x for x in v.load(queue)}
assert len(original)==551
proven=v.load(d1)+[x for x in v.load(d2) if x.get('research_status')=='documented_model_reference']+v.load(cumulative)
known={v.indexkey(x) for x in proven}
assert len(known)==len(proven) and known<=original.keys()
residual=set(original)-known
previous={v.indexkey(x):x for x in v.load(old)}
pointers={v.indexkey(x):x for x in v.load(ptr)}
assert set(pointers)==residual and residual<=previous.keys()
# Group only shared, documented blockers; avoid aggregation solely by family lemma.
groups={
 'register_en_st_stabulum':('st','en',{44482,307646,297276,625252,574818,578411,129947}),
 'register_en_st_stadium':('st','en',{126069}),
 'register_de_pon_praepositio':('pon','de',{10807}),
 'register_en_cogn_praecognitio':('cogn','en',{151924}),
 'clipping_en_anim':('anim','en',{9714}),
 'sense_specific_de_ag_aktivator':('ag','de',{1160899}),
 'lexical_scope_en_activ_autocatalysis':('ag','en',{308648,308649})
}
status_to_lane={
 'johnson_exact_origin_no_model_anchor':'model_registry',
 'primary_fandom_sources_clipping_confirmed_no_intact_formative':'deformation_or_clipping',
 'japanese_primary_transcript_confirms_loss_of_formative':'deformation_or_clipping',
 'precise_legal_sense_documented_with_form_loss':'deformation_or_clipping',
 'independent_lexicography_supports_related_but_deformed_route':'deformation_or_clipping',
 'derived_penalty_verb_no_verified_zero_form_model':'model_registry',
 'exact_positive_gloss_negative_anchor_invalid':'model_registry',
 'exact_uk_glacial_definition_donor_not_proven':'formation_or_form',
 'exact_synonym_not_independently_established':'exact_attestation',
 'independent_nickname_evidence_no_origin_or_material_scope':'formation_or_form',
 'technical_gloss_not_equivalent_to_instability_of_equilibrium':'sense_conflict'
}
plans={
 'model_registry':('existing_registry_artifact','Find a new authoritative model record for the exact documented branch. Do not repeat dictionary attestation searches or invent an ID.'),
 'deformation_or_clipping':('methodology_or_exact_boundary','Require decisive boundary evidence or a documented methodological rule; do not infer an intact formative.'),
 'formation_or_form':('independent_exact_derivation','Check only the missing directional formation link or exact form; never propagate on spelling.'),
 'exact_attestation':('independent_exact_usage','Seek an original use matching the archived sense and grammatical category. Do not count mirrors of the same glossary.'),
 'sense_conflict':('source_gloss_resolution','Preserve the exact archived gloss and counterevidence; do not silently repair it.'),
 'read_generic_review':('previous_review_first','Read the existing proof locator, then isolate the single missing check.'),
 'no_indexed_review':('scope_triage','Verify the archived scope and search for an independent lexical attestation; do not treat lack of a pointer as proof of no earlier research.')
}
rows=[]
for k in sorted(residual):
 x=pointers[k]
 s=x['source'][1]
 matches=[name for name,(f,l,ids) in groups.items() if x['language']==l and x['family'].endswith(':'+f) and s in ids and (name!='register_en_st_stadium' or x['source'][2] in {2,3})]
 assert len(matches)<=1
 prior=previous[k]['next_lane']
 latest=(x['previous_reviews'][-1:] or [{}])[0].get('status')
 lane=status_to_lane.get(latest,prior)
 if matches and matches[0]=='clipping_en_anim': lane='deformation_or_clipping'
 if matches and matches[0]=='lexical_scope_en_activ_autocatalysis': lane='exact_attestation'
 dependency,action=plans[lane]
 row=x|dict(previous_lane=prior,lane=lane,dependency=dependency,next_action=action,
             batch=matches[0] if matches else 'single:'+v.sha(json.dumps(k, ensure_ascii=False, separators=(',',':')).encode()))
 rows.append(row)
batches={}
for row in rows:
 b=batches.setdefault(row['batch'],dict(id=row['batch'],lane=row['lane'],dependency=row['dependency'],scopes=[]))
 assert (b['lane'],b['dependency'])==(row['lane'],row['dependency'])
 b['scopes'].append({k:row[k] for k in ('family','language','census_key','reference','source')})
assert sum(len(b['scopes']) for b in batches.values())==len(rows)
serialize=lambda x: json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'
for f,data in [('frontier.jsonl.gz',rows),('batches.jsonl.gz',sorted(batches.values(),key=lambda x:(-len(x['scopes']),x['id'])))]:
 (dest/f).write_bytes(gzip.compress(''.join(map(serialize,data)).encode(),mtime=0))
receipt=dict(original=len(original),documentary=len(known),pending=len(rows),historical_frontier=len(previous),
    removed_since_old=len(set(previous)-residual),lanes=dict(C.Counter(x['lane'] for x in rows)),by_language=dict(C.Counter(x['language'] for x in rows)),
    rows_with_prior_review=sum(bool(x['previous_reviews']) for x in rows),dependency_batches=len(batches),
    grouped_rows=sum(len(b['scopes']) for b in batches.values() if len(b['scopes'])>1),canonical_changes=False,
    input_sha256={n:v.sha(P.Path(x).read_bytes()) for n,x in [('queue',queue),('prior_frontier',old),('pointers',ptr),('cumulative',cumulative)]},
    output_sha256={n.name:v.sha(n.read_bytes()) for n in sorted(dest.iterdir())})
(dest/'receipt.json').write_text(serialize(receipt))
print(serialize(receipt).strip())

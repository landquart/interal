#!/usr/bin/env python3
"""Measure separate exact formation, identity and frequency work without closing any row."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en','de','ru'}
OUT=['threshold','proof_links','identity']
def read(p):return map(json.loads,gzip.open(p,'rb'))
def run(n,stage,out):
 home=n/f'active-handoff-v{stage}'
 lanes={}; retrieval=collections.defaultdict(list)
 for lane in ('less','cond'):
  w=home/lane; meta=json.loads((w/f'{lane}-receipt.json').read_text())
  require(meta['lane']==lane,'incorrect handoff lane')
  for f in meta['outputs']:require(digest(w/f['file'])==f['sha256'],'source close audit export drift')
  line=json.loads((n/f'v{stage}-proof/{lane}-postroot-lineage-census.json').read_text())
  require(line['sqlite_sha256']==meta['database_sha256'],'lineage and handoff DB differ')
  c=collections.defaultdict(collections.Counter)
  memberships=collections.Counter()
  for a in read(w/f'{lane}-residual-scope-coverage.jsonl.gz'):
   r=a['payload']; memberships[r['language'],r['status']]+=1
  data=w/f'{lane}-exact-recorded-competition.jsonl.gz'
  for a in read(data):
   l=a['language'];require(a['lane']==lane and l in N,'scope outside accepted languages')
   kind,ref,model,queue=a['kind'],a['ref'],a['model'],a['next_verified_scope']
   typed=kind=='external' and isinstance(ref,str) and '\t' in ref
   bare=kind=='external' and not typed
   rank=bool(a['comparator_can_affect_representative'])
   count=c[l];count['exact_rank_positions']+=1
   if 'prove_same' in queue:work='scope_dependent'
   elif queue.startswith('establish_exact_pos_and_lexical_identity'):work='identity_before_transfer'
   elif queue.startswith('obtain_first_formative_and_exact_reading'):work='new_formation_or_reading_evidence'
   elif queue.startswith('source_proof_available_check_exact_admitted_reading_and_scope'):work='existing_evidence_requires_scope_routing'
   elif queue.startswith('documented_incomplete_or_conflicting_first_event'):work='conflicting_or_incomplete_first_event'
   elif queue.startswith('join_exact_archival_and_protected_identity_context'):work='protected_or_archived_identity_gate'
   elif queue.startswith('archive_morphology_confirmed'):work='complete_archived_morphology_not_admission_or_frequency'
   else:work='recorded_scope_recheck'
   count[f'formation:{work}']+=1
   count['rank_priority_positions']+=rank
   count['outside_named_typed']+=typed
   count['outside_bare_or_anonymous']+=bare
   if typed or bare and ref is not None:
    require(a['admissibility_not_inferred'],'outside compare made into admission')
    loc=ref.split('\t',1) if typed else [ref,None]
    retrieval[tuple([l,*loc])].append(dict(lane=lane,model=model,rank_ordinal=a['rank_ordinal'],pool_sha256=a['pool_sha256'],
       next_morphology=work,rank_priority=rank,has_existing_proof_links=bool(a['proof_links'])))
  for l,k in c.items():require(sum(v for name,v in k.items()if name.startswith('formation:'))==k['exact_rank_positions'],'classification lost compared row')
  lanes[lane]=dict(pinned_sqlite_sha256=meta['database_sha256'],recorded_positions_by_language=c,
   separate_active_prefix_candidate_buckets={l0:j['nontrivial_prefix_buckets_remaining']for l0,j in line['by_language'].items()},
   original_36_residual_dispositions=[list(k)+[v]for k,v in sorted(memberships.items())])
 require(all(a['pinned_sqlite_sha256'] for a in lanes.values()) and len(lanes)==2,'missing required lane')
 groups=[]
 for (l,w,pos),x in retrieval.items():
  scopes={(r['lane'],r['model'],r['rank_ordinal'],r['pool_sha256']) for r in x}
  require(len(scopes)==len(x),'duplicate independently scoped exact rank input')
  groups.append(dict(language=l,word=w,explicit_pos=pos,retrieval_only_not_exact_identity=True,distinct_model_questions=x,
   sort_priority=[-sum(r['rank_priority'] for r in x),-len({r['model']for r in x}),-len(x)]))
 groups.sort(key=lambda r:(r['sort_priority'],r['language'],r['word'],r['explicit_pos']or''))
 output=out/'deduplicated-lookup-links.jsonl.gz'
 output.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in groups).encode(),mtime=0))
 receipt=dict(stage=stage,lanes=lanes,unique_search_buckets_not_unique_proven_lexemes=len(groups),absolute_closure_not_inferred=True,
    no_global_certifications_or_index_mutations=True,frequency_overlap_alone_is_not_morphology_blocker=True,
    deduplicated_lookup_links_sha256=digest(output))
 (out/'formation-vs-frequency-receipt.json').write_text(canon(receipt)+'\n')
 print(canon(dict(lookup_groups=len(groups),lane_exact_positions={l:{k:n0['exact_rank_positions']for k,n0 in z['recorded_positions_by_language'].items()}for l,z in lanes.items()},sha256=digest(output))))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--version',type=int,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);run(a.root,a.version,a.out)

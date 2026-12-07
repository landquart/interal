#!/usr/bin/env python3
"""Route previously invisible native dictionary source heads to exact live comparison slots."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(lexical,export,path):
 groups={u['original_requested_head']:u for u in map(json.loads,gzip.open(lexical,'rb'))if u['locators']}
 rows=[];stats=collections.Counter();distinct=set();source_digests={}
 for lane in ('less','cond'):
  p=export/lane/f'{lane}-exact-recorded-competition.jsonl.gz';d=digest(p);source_digests[lane]=d
  rs=[(i,b,json.loads(b))for i,b in enumerate(gzip.open(p,'rb'),1)]
  pm={(x['model'],x['ref']):x for _,b,x in rs if x['language']=='de' and x['kind']=='external'}
  for i,b,x in rs:
   if x['language']!='de' or x['kind']!='external':continue
   w=x['ref']
   if not w or '\t' in w or w not in groups:continue
   require(x['unmerged_rank_identity']and x['admissibility_not_inferred'],'case retrieval cannot operate on a silently resolved identity')
   look=groups[w];loc=look['locators'];independent=[]
   for t in loc:
    assert t['original_head'].lower()==w.lower() and t['original_head']!=w
    key=x['model'],t['original_head']+'\t'+t['original_pos']
    q=pm.get(key)
    if q is not None:
     independent.append(dict(ref=q['ref'],rank_ordinal=q['rank_ordinal'],exact_typed_pool_sha256=q['pool_sha256'],
                        proof_links=list(q['proof_links']),must_not_merge_with_untyped=True))
   stats[lane,'found_case_only_original_loci']+=1
   stats[lane,'original_can_affect_current_representative']+=x['comparator_can_affect_representative']
   stats[lane,'already_has_local_retrieval_or_proof_links']+=bool(x['proof_links'])
   stats[lane,'no_prior_attached_lookup']+=not x['proof_links']
   stats[lane,'parallel_typed_current_record_not_same_identity']+=bool(independent)
   distinct.add(w)
   rows.append(dict(lane=lane,model=x['model'],legacy_reference=w,rank_record_line=i,rank_record_sha256=sha(b),export_sha256=d,
        exact_live_pool_sha256=x['pool_sha256'],rank_ordinal=x['rank_ordinal'],
        retained_current_proofs=x['proof_links'],source_locator_candidates=loc,parallel_typed_distinct_records=independent,
        exact_casing_search_only_no_rank_membership_frequency_or_identity_change=True))
 path.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0))
 return dict(input_original_case_locator_sha256=digest(lexical),comparison_export_sha256=source_digests,
   projector_roles=len(rows),separate_lowercase_retrieval_words=len(distinct),worklist_sha256=digest(path),
   counts=[[*k,v]for k,v in sorted(stats.items())],case_remains_lexical_identity_unproven=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('lexical','export','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();print(canon(run(a.lexical,a.export,a.out)))

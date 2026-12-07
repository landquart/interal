#!/usr/bin/env python3
"""Deduplicate physical dictionary retrieval while keeping every model question separate."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(worklist,out):
 edges={}; signature={}; counts=collections.Counter(); no_physical=collections.Counter()
 for z in map(json.loads,gzip.open(worklist,'rb')):
  l=z['language']
  for p in z['projections']:
   lane=p['lane'];kind=z['kind'];ref=z['reference'];m=z['model']
   route=p['next_documentary_gate']
   locators=p['unlinked_physical_slots']
   if not locators:
    if p.get('continue_morphology_independently'):no_physical[l,kind,route]+=1
    continue
   require(kind=='external' and isinstance(ref,str) and '\t' in ref,'a physical locator does not identify a bare spelling')
   word,pos=ref.split('\t',1)
   for s in locators:
    phys=(l,s['source'],s['line'],s['raw_sha256'],s['slot'])
    ident=(word,pos,s['stable_reading'])
    if phys in signature:require(signature[phys]==ident,'physical source has incompatible lexical signatures')
    signature[phys]=ident
    rid=(lane,m,kind,ref,p['exact_rank_ordinal'])
    bucket=edges.setdefault(phys,{})
    e=dict(lane=lane,model=m,kind=kind,reference=ref,rank_ordinal=p['exact_rank_ordinal'],
         exact_current_pool_sha256=p['exact_current_model_pool_sha256'],
         exact_current_rank_line=p['exact_current_rank_export_line'],
         exact_current_rank_row_sha256=p['exact_current_rank_export_line_sha256'],
         route=route,possible_rank_priority=p['priority_candidate'],
         proof_count=p['proof_count'],continue_morphology_even_if_frequency_dominated=True)
    require(rid not in bucket or bucket[rid]==e,'one scoped question has multiple competing current payloads')
    bucket[rid]=e
 kinds=collections.Counter();packs=[]
 for phys,b in edges.items():
  l,ed,line,d,slot=phys;w,p,key=signature[phys]
  r=list(b.values());r.sort(key=lambda t:(t['lane'],t['model'],t['reference'],t['rank_ordinal']))
  kinds[l,'projected_exact_slot_links']+=len(r)
  kinds[l,'physical_requests']+=1
  kinds[l,'multi_model_source_retrieval']+=len({t['model']for t in r})>1
  kinds[l,'both_lanes_share_original_reading']+=len({t['lane']for t in r})>1
  require(all(t['continue_morphology_even_if_frequency_dominated']for t in r),'ranking alone cannot drop morphology')
  priority=[sum(t['possible_rank_priority']=='recorded_model_overlap_still_requires_work' for t in r),len({t['model']for t in r}),len(r)]
  packs.append(dict(language=l,source_edition_sha256=ed,physical_line=line,raw_sha256=d,source_slot=slot,word=w,pos=p,stable_reading=key,
    linked_distinct_model_questions=r,priority=priority,linking_is_retrieval_only_not_shared_model_or_admission=True))
 packs.sort(key=lambda x:(tuple(-v for v in x['priority']),x['language'],x['word'],x['pos'],x['physical_line'],x['source_slot']))
 data=''.join(canon(x)+'\n'for x in packs).encode()
 out.write_bytes(gzip.compress(data,mtime=0))
 return dict(projected_links_not_unique_words_or_closed_cases=True,input_sha256=digest(worklist),exact_workpack_sha256=digest(out),
  exact_source_request_count=len(packs),per_language_and_projection_count=[[*k,v]for k,v in sorted(kinds.items())],
  without_physical_slot_kept_separate=[[*k,v]for k,v in sorted(no_physical.items())])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('worklist',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 print(canon(run(a.worklist,a.out)))

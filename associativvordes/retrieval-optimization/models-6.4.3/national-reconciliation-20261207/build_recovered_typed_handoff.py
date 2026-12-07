#!/usr/bin/env python3
"""Route physically recovered prior observations to independently typed current competitors."""
import argparse,gzip,json,hashlib
from collections import defaultdict,Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
def get(path):
 for s in gzip.open(path,'rb'):
  yield json.loads(s), hashlib.sha256(s.rstrip(b'\n')).hexdigest()
def save(p,ls):
 b=gzip.compress(''.join(canon(x)+'\n'for x in ls).encode(),mtime=0);p.write_bytes(b[:9]+bytes([255])+b[10:])
def run(recovered,handoff,out):
 r=json.loads((recovered/'receipt.json').read_text())
 b=recovered/'legacy-grouped-external-provenance.jsonl.gz'
 require(digest(b)==r['rank_ledger']['sha256'],'replayed earlier source archive changed')
 now={};sources={}
 for l in ('less','cond'):
  p=handoff/l/f'{l}-exact-recorded-competition.jsonl.gz'
  sources[l]=digest(p)
  for q,sh in get(p):
   if q['kind']!='external' or not q['ref'] or '\t' not in q['ref']:continue
   require((l,q['model'],q['ref']) not in now,'duplicate exact contemporary typed row')
   now[l,q['model'],q['ref']]=q,sh
 m=defaultdict(list);c=Counter()
 for z,h in get(b):
  require(z['original_reference_POS'] is None and z['no_POS_or_lexical_identity_assigned'],'bare comparison may not be typed')
  l=z['lane'];model=z['model'];lang=z['language']
  for x in z['retained_old_observations']:
   w=x['documented_source_word']; pos=x['separate_documented_source_POS']
   if not w or not pos or not x['source_raw_scoped_loci']:continue
   typed=w+'\t'+pos
   n=now.get((l,model,typed))
   if not n:c[lang,'none_independent_current_typed']+=1;continue
   q,nh=n
   require(q['language']==lang,'language changed')
   if q['proof_links']:c[lang,'already_documented_avoid_repeat']+=1;continue
   c[lang,'typed_without_scope_proof']+=1
   m[lang,model].append(dict(lane=l,model=model,reference=typed,word=w,pos=pos,rank_ordinal=q['rank_ordinal'],
       rank_pool_sha256=q['pool_sha256'],rank_record_sha256=nh,raw_typed_rank_row=['external',typed,q['old_F_upper'],q['current_F_upper']],
       can_affect_representative=q['comparator_can_affect_representative'],incumbent_floor=q['confirmed_F_floor'],
       original_historical_source_loci=x['source_raw_scoped_loci'],bare_source_context_link_sha256=h,does_not_join_bare_POS_or_sense_to_typed=True))
 ls=[]
 for (l,m0),a in m.items():
  scope={(x['reference'],) for x in a}
  keys={(x['lane'],x['model'],x['reference'],x['rank_ordinal']):x for x in a}
  items=list(keys.values())
  ls.append(dict(language=l,model=m0,physical_lookup_keys=len(scope),typed_rank_positions=len(items),
         positions_that_can_affect_current_representative=sum(r['can_affect_representative'] for r in items),
         queue=items,morphological_role_still_requires_exact_evidence=True))
 ls.sort(key=lambda x:(-x['physical_lookup_keys'],-x['positions_that_can_affect_current_representative'],x['language'],x['model']))
 out.mkdir(parents=True,exist_ok=True)
 dest=out/'exact-typed-carry-forward-by-model.jsonl.gz';save(dest,ls)
 result=dict(only_retrieval_no_membership_or_rank_change=True,ranks=sources,original_source_manifest_sha256=digest(b),
             groups=len(ls),scope_counts=sorted(c.items()),output_sha256=digest(dest))
 (out/'receipt.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('recovered','handoff','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.recovered,a.handoff,a.out)

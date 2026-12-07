#!/usr/bin/env python3
"""Use strict inequalities to reorder work, keeping the complete source inventory."""
import argparse,collections, gzip,hashlib,json
from pathlib import Path
C=collections.Counter
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def read(p):return map(json.loads,gzip.open(p,'rb'))
def run(root,receipt,out):
 report=json.loads(receipt.read_bytes())
 checked=receipt.parent/'witness-prioritized-rank-only-comparisons.jsonl.gz'
 raw=root/'prioritized-national-worklist.jsonl.gz'
 assert sha(checked.read_bytes())==report['output_sha256']
 prior={}
 for l in ('less','cond'):
  p=root/l/f'{l}-exact-recorded-competition.jsonl.gz'
  locks=report['inputs'][l]
  assert sha(p.read_bytes())==locks[p.name] and sha(raw.read_bytes())==locks[raw.name]
  for x in read(p):
   k=(l,x['model'],x['kind'],x['ref'])
   prior.setdefault(k,{})[x['rank_ordinal']]=(x['pool_sha256'],sha(canon(x).encode()),x)
 safe=collections.defaultdict(dict)
 for x in read(checked):
  k=x['lane'],x['model'],x['kind'],x['reference']
  j=x['rank_ordinal'];u=prior[k][j]
  assert (x['exact_pool_sha256'],x['exact_export_row_sha256'])==u[:2] and x['comparison_F_upper']==u[2]['current_F_upper']<x['witness_F_lower']
  assert x['no_sole_representative_certified'] and x['no_membership_omitted'] and x['comparison_record_kept'] and j not in safe[k]
  safe[k][j]=x
 work=list(read(raw)); ids={(x['language'],x['word'],x['lookup_pos']) for x in work}
 assert len(ids)==len(work)
 stats=C(); plan=[]; flattened=[]
 for old in work:
  if not old['needs_first_locus']:
   stats[old['language'],'already_has_first_locus']+=1
  mscore=collections.defaultdict(float); links=[]
  for a in old['links']:
   k=(a['lane'],a['model'],a['kind'],a['reference'])
   # A shared envelope is deprioritized only if every current distinct
   # mirrored slot with that key is proven, never via one favored origin.
   v=safe.get(k,{})
   settled=bool(v) and set(v)==set(prior[k])
   if not settled and a['status']=='needs_exact_documentary_work':
    f,u=a['representative_floor'],a['ceiling']; s=1 if f is None else 1+(u-f)/100 if u>=f else 0
    mscore[a['family'],a['model']]=max(mscore[a['family'],a['model']],s)
   links.append(dict(original=a,strict_active_witness_cannot_win_if_comparison_is_valid=settled,
        rank_only_witness_references=[dict(rank_ordinal=j,F_witness_lower=x['witness_F_lower'],F_compared_upper=x['comparison_F_upper'],
           actual_approved_lexeme=x['documented_witness']) for j,x in sorted(v.items())] if settled else []))
   if settled:stats[old['language'],'rank_only_proof_links_left_in_inventory']+=1
  stale2=old['needs_first_locus'] and not any(mscore.values())
  if stale2:stats[old['language'],'no_priority_for_representative_work_keep_morphology']+=1
  score=round(sum(mscore.values())+.15*sum(v>0 for v in mscore.values())+(.10 if old['lookup_pos'] and mscore else 0),9)
  plan.append(dict(lookup=old,guarded_rank_work_priority=score,can_defer_representative_search=stale2,
    full_morphology_work_is_preserved=True,comparisons=links))
 assert {(p['lookup']['language'],p['lookup']['word'],p['lookup']['lookup_pos']) for p in plan}==ids
 # Expose an independently machine-consumable exact ranking agenda as well.
 for k,rr in sorted(prior.items(),key=lambda z:repr(z[0])):
  for j,(_,_,v) in sorted(rr.items()):
   x=safe.get(k,{}).get(j); l,m,t,r=k
   if x: gate='defer_for_representative_only'
   elif not v['comparator_can_affect_representative']:gate='already_outside_recorded_representative_priority'
   else:gate='keep_for_representative_work'
   stats[v['language'],l,gate]+=1
   flattened.append(dict(lane=l,model=m,kind=t,reference=r,rank_ordinal=j,gate=gate,witness=x,
       exact_pool_sha256=v['pool_sha256'],no_deletion_from_full_inventory=True))
 plan.sort(key=lambda p:(-p['guarded_rank_work_priority'],p['lookup']['language'],p['lookup']['word'],p['lookup']['lookup_pos'] or ''))
 out.mkdir(parents=True,exist_ok=True)
 files={}
 for n,rows in [('search-priority-with-full-inventory.jsonl.gz',plan),('rank-only-work-queue.jsonl.gz',flattened)]:
  b=gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0);(out/n).write_bytes(b);files[n]=dict(n=len(rows),sha256=sha(b))
 audit=dict(files=files,counts=[[list(k),v] for k,v in sorted(stats.items())],proof_receipt_sha256=sha(receipt.read_bytes()),
         exact_original_first_locus_and_all_rank_rows_preserved=True,no_index_or_model_edits=True)
 (out/'witness-search-priority-receipt.json').write_text(canon(audit)+'\n')
 print(canon(audit))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('export','proof','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.export,a.proof,a.out)

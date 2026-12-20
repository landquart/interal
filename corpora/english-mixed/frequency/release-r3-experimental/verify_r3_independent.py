#!/usr/bin/env python3
"""Verify R3 numerator/denominator and D415 delta independently of SQLite reduction."""
import argparse,collections as C,csv,json
from decimal import Decimal
from pathlib import Path
import zstandard as zstd
import stage1_build as base
from verify_revised_ipm import value,pairs,profile,global_head_proof,zero_filter
from audit_stage5_final import NONREAL
ACCEPT='observed_dictionary_head'
MAIN='english_mixed.lemma.cleaned_ipm6.json'

def sha(p):return base.strong(p)
def read(p):return json.loads(p.read_bytes())
def load_counts(p):
 rr={}
 for x in base.zlines(p):
  key=tuple(x[:-1]);n=x[-1];assert key not in rr and n>0
  rr[key]=n
 return rr
def signed_counter(a,b):
 z=C.Counter(b);z.subtract(a);return zero_filter(z)
def schema(rows):
 ds=C.Counter(); statuses=C.Counter(); hh=C.Counter();prof=C.Counter()
 for (s,g,f,l,p,cls),n in rows.items():
  if p not in NONREAL:ds[s,g,f]+=n
  statuses[cls]+=n
  if cls==ACCEPT:hh[l,p]+=n;prof['genre',g,l,p]+=n;prof['source',s,l,p]+=n
 return ds,statuses,hh,prof
def merge(first,second,ds0,ds1):
 a,b=profile(first,ds0),profile(second,ds1);x,y=next(a,None),next(b,None); k=C.Counter(); cnt=C.Counter();changed=[]
 while x is not None or y is not None:
  if y is None or x is not None and x[0]<y[0]:
   key,n=x;m=0;x=next(a,None);cnt['R2']+=1
  elif x is None or y[0]<x[0]:
   key,m=y;n=0;y=next(b,None);cnt['R3']+=1
  else:
   key,n=x;m=y[1];x=next(a,None);y=next(b,None);cnt['R2']+=1;cnt['R3']+=1
  if n!=m:k[key]=m-n
  l,p=key[:2];d0=ds0[l][p];d1=ds1[l][p]
  if n!=m or d0!=d1:
   if value(n,d0)!=value(m,d1):cnt['rounded_ipm_differences']+=1
   if n!=m:changed.append([*key,n,m,d0,d1,format(value(n,d0),'f'),format(value(m,d1),'f')])
 return dict(k),cnt,changed
def indexcheck(snapshot,a,b):
 k0={l for l,_ in a};k1={l for l,_ in b};keys=set(); fam=set(); cc=C.Counter()
 for r in csv.DictReader(snapshot.open(),delimiter='\t'):
  q=(r['lemma_id'],r['sense_id']);f=r['family_id']; assert q not in keys;keys.add(q)
  if f.strip():fam.add(f)
  else:assert r['disposition']=='not_in_working_register';cc['no_working_family']+=1
  l=r['lemma'];u=r['upos'];t=l,u;cc.update(R2_exact_lemma=l in k0,R3_exact_lemma=l in k1,R2_exact_lemma_and_POS=t in a,R3_exact_lemma_and_POS=t in b,
   lemma_availability_changed=(l in k0)!=(l in k1),compatible_POS_availability_changed=(t in a)!=(t in b),compatible_count_changed=a.get(t,0)!=b.get(t,0))
 assert len(keys)==1748 and len(fam)==112 and cc['no_working_family']==153
 return {'index_never_written':True,'records':len(keys),'families':len(fam),'snapshot_sha256':sha(snapshot),'comparison':dict(cc)}
def run(a):
 n2=a.r2_data;n3=a.r3_data
 p2=a.r2_stage5/'stage5'/'stage5-manifest.json';p3=a.r3_stage5/'stage5'/'stage5-manifest.json'
 s2=read(n2/'stage6-receipt.json');s3=read(n3/'stage6-receipt.json');m2=read(p2);m3=read(p3)
 assert s2['input_stage5_manifest_sha256']==sha(p2) and s3['input_stage5_manifest_sha256']==sha(p3)
 for n,r in ((n2,s2),(n3,s3)):
  for k,h in r['artifact_sha256'].items():assert sha(n/k)==h
 for k in ('stage2_manifest_sha256','blocks','documents','sources','genres','clean_preliminary_words'):
  assert s2[k]==s3[k],k
 c0={};c1={};d0={};d1={}; blocks=0
 for n,t in m2['blocks_sha256'].items():
  u=m3['blocks_sha256'][n]
  assert t['patch']==u['patch'] and t['annotation']==u['annotation']
  if t['counts']==u['counts']:continue
  name=f"counts-{int(n):04d}.jsonl.zst";q2=a.r2_stage5/'counts'/name;q3=a.r3_stage5/'counts'/name
  assert sha(q2)==t['counts'] and sha(q3)==u['counts']
  c0[n]=load_counts(q2);c1[n]=load_counts(q3);blocks+=1
 def combine(c):
  x=C.Counter()
  for k in c:x.update(c[k])
  return x
 D,H,L,P=schema(signed_counter(combine(c0),combine(c1)))
 def ds_tbl(z):return {tuple(e[:-1]):e[-1] for e in z['counts_by_source_genre_fold_denominators']}
 ds0=ds_tbl(s2);ds1=ds_tbl(s3); assert signed_counter(ds0,ds1)==zero_filter(D)
 assert signed_counter(s2['word_dispositions'],s3['word_dispositions'])==zero_filter(H)
 assert s3['denominator']-s2['denominator']==sum(D.values()) and s3['tokens']-s2['tokens']==sum(H.values())
 pair2=pairs(n2,s2['denominator']);pair3=pairs(n3,s3['denominator'])
 assert signed_counter(pair2,pair3)==zero_filter(L)
 ranks2=global_head_proof(n2,pair2,s2['denominator']);ranks3=global_head_proof(n3,pair3,s3['denominator']);assert len(ranks2)==s2['accepted_headwords'] and len(ranks3)==s3['accepted_headwords']
 ds2=read(n2/'subcorpus-statistics.json')['denominators'];ds3=read(n3/'subcorpus-statistics.json')['denominators']
 calc=C.Counter()
 for (src,g,f),n in D.items():calc['source',src]+=n;calc['genre',g]+=n;calc['fold',str(f)]+=n;calc['corpus','all']+=n
 assert {(k,u):n for k in ds3 for u,n in signed_counter(ds2[k],ds3[k]).items()}==zero_filter(calc)
 diff,cs,pr=merge(n2,n3,ds2,ds3);assert diff==zero_filter(P)
 con0=s2['denominator'];con1=s3['denominator']
 change=zero_filter(L)
 a.out.mkdir(exist_ok=False,parents=True)
 with (a.out/'delta-lemma-pos-ipm.tsv').open('x') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(('lemma','upos','R2_count','R3_count','R2_ipm','R3_ipm'))
  for l,p in sorted(change):
   o=pair2.get((l,p),0);n=pair3.get((l,p),0);w.writerow((l,p,o,n,value(o,con0),value(n,con1)))
 with (a.out/'delta-profile-counts.tsv').open('x') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(('scope','subcorpus','lemma','upos','R2_count','R3_count','R2_D','R3_D','R2_ipm','R3_ipm'));w.writerows(pr)
 out={'mechanical_independent_before_after_IPM':True,'published_profiles_independently_recomputed_line_by_line':dict(cs),'reconciled_count_block_deltas':blocks,
      'receipts':{'baseline_R2':sha(n2/'stage6-receipt.json'),'revised_R3':sha(n3/'stage6-receipt.json')},
      'R2_counts':{k:s2[k] for k in ('documents','tokens','denominator','confirmed_numerator','accepted_headwords','lemma_pos_pairs','confirmed_singletons')},
      'R3_counts':{k:s3[k] for k in ('documents','tokens','denominator','confirmed_numerator','accepted_headwords','lemma_pos_pairs','confirmed_singletons')},
      'deltas':{'lemma_keys_added':len(ranks3.keys()-ranks2.keys()),'lemma_keys_removed':len(ranks2.keys()-ranks3.keys()),'global_lemma_pos_count_rows':len(change),
      'rank_positions_changed':sum(ranks2[k][0]!=ranks3[k][0] for k in ranks2.keys()&ranks3.keys()),'numerator_status_counts':zero_filter(H),'genre_denominator_changes':[list(x) for x in sorted((g,v) for (k,g),v in calc.items() if k=='genre' and v)]},
      'index_D415_comparison':indexcheck(a.index,pair2,pair3),'R2_rank_sha256':sha(n2/MAIN),'R3_rank_sha256':sha(n3/MAIN),'acceptance_not_inferred':True}
 base.put_json(a.out/'R3_INDEPENDENT_VERIFICATION.json',out);print(base.dump(out),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('r2-data','r3-data','r2-stage5','r3-stage5','index','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())

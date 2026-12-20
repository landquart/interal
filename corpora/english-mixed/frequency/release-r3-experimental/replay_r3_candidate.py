#!/usr/bin/env python3
"""Replay reviewed English occurrence edits and two bounded token merges, never alter corpus files."""
from __future__ import annotations
import argparse,collections as C,concurrent.futures as cf,copy,hashlib,json,os
from pathlib import Path
import zstandard as zstd
import stage1_build as base
import english_context_patches as en
from audit_stage5_final import Evidence,classification,folded,NONREAL
from verify_stage7 import parser

def sha(p): return base.strong(p)
def read(p): return json.loads(p.read_bytes())
def sealed(p,x):
 with p.open('x') as q:q.write(base.dump(x)+'\n')
def hashval(x):return hashlib.sha256(base.dump(x).encode()).hexdigest()
SCHEME='interal-en-mixed-R3-context-adjudication-and-dual-reviewed-exact-development-v3'
VERBAL='4d46314c95e742f952ae53a3c398d9c55ee559965421048546a0b254be122bf3'
LEXICAL='69ed88d6dcffd304f394e7a6792a4368810560e52789fb83b97df53f8cfd101d'
OUTCOMES={'real_error','boundary_error','reference_error','alternative','unresolved'}
R2_PATCH='79cfa61e9e84b67aaf3443800e8e3abcb392022060f20ec51ee97fb3c481f876'
R3_DIAG='441f617f72d1161926c49994a79f6e8813cc01584406e837e445cfbb3f860a36'
ETYPES={'E026':('NOUN','PUNCT','ADJ'),'E031':('NOUN','PUNCT','INTJ')}
EV=None

def remap(t,pos,lemma,xpos,feats):
 return [t[0], t[1] if lemma=='keep' else lemma, pos, t[3] if xpos=='keep' else xpos,t[4] if feats=='keep' else feats,*t[5:]]

def load_initial(infile,dec):
 assert sha(infile)==R3_DIAG
 src={x['id']:x for x in read(infile)}; cases=[]; results={}; ct=C.Counter();axes=C.Counter()
 for line in dec.read_text().splitlines():
  k,outcome,l,p,x,m,refs,note=line.split('\t',7)
  assert k in src and k not in results and len(note)>25 and outcome in OUTCOMES
  ct[outcome]+=1;z=src[k];axes[z['kind']]+=1
  result={'id':k,'cohort':'opened_570_diagnostic','axis':z['kind'],'decision':outcome,'criterion_reference_keys':refs.split('|'),'reason_ru':note,'baseline_upos':None if z['baseline'] is None else z['baseline'][1],'blind_model_upos':z['gold'][1], 'changed':outcome in ('real_error','boundary_error')}
  results[k]=result
  if not result['changed']:
   assert [l,p,x,m]==['-']*4
   continue
  cases.append({**z,'mode':outcome,'chosen':[l,p,x,m],'reason_keys':result['criterion_reference_keys']})
 assert len(results)==len(src)==46 and ct=={'real_error':22,'boundary_error':2,'reference_error':8,'alternative':13,'unresolved':1}
 return cases,dict(results),ct,axes
def init(path):
 global EV;EV=Evidence(path)

def oldr2(rows,expected):
 got=list(rows)
 for s in expected:
  assert s['ordinal_sentence']>0 and s['ordinal_token']>0
  j,k=s['ordinal_sentence'],s['ordinal_token']
  n=[i for i,(jj,kk,_) in enumerate(rows) if (jj,kk)==(j,k)]
  assert len(n)==1
  i=n[0]; a=got[i][2]
  assert a==s['expected_old_token'] and a==rows[i][2]
  z=s['revised_token']
  assert a[0]==z[0] and a[5:]==z[5:] and ((a[2] in NONREAL)==(z[2] in NONREAL))
  got[i]=(j,k,z)
 return got

def edits(source,rows,cases):
 hashed=base.HASH(source.encode()); preserved=[]; seq_changes={};to={}
 for p in cases:
  assert p['clean_sha']==hashed
  start,end=p['exact_span']; assert source[start:end]==p['surface']; l,u,x,m=p['chosen']
  coords=[i for i,(_,_,t) in enumerate(rows) if t[6]<end and t[7]>start]
  assert coords and coords==list(range(coords[0],coords[-1]+1)) and not any(i in to for i in coords)
  items=[rows[i] for i in coords]; old=[r[2] for r in items]
  if p['mode'] in ('real_error','development_lemma','development_pos'):
   assert len(old)==1 and old[0][6:8]==[start,end] and list(items[0])==p['exact_token'] and old[0][2] not in NONREAL and u not in NONREAL
   new=remap(old[0],u,l,x,m); assert new[:1]+new[5:]==old[0][:1]+old[0][5:] and old[0][1:5]!=new[1:5]
   if p['mode']=='development_lemma':assert new[2:]==old[0][2:] and new[1]!=old[0][1] and lexical_support(new,EV)
   if 'checked_revised_token' in p:assert new==p['checked_revised_token']
  else:
   assert p['mode']=='boundary_error' and tuple(t[2] for t in old)==ETYPES[p['id']]
   assert old[0][6]==start and old[-1][7]==end and all(t[7]==y[6] for t,y in zip(old[:-1],old[1:],strict=True))
   assert ''.join(t[0] for t in old)==source[start:end]
   new=[source[start:end],l,u,x,m,old[-1][5],start,end]
  seq_changes[p['id']]={'id':p['id'],'mode':p['mode'],'source_span':p['exact_span'],'expected_old_records':items,'revised_record':[items[0][0],items[0][1],new]}
  to[coords[0]]=new
  for i in coords[1:]:to[i]=None
 assert len(seq_changes)==len(cases)
 revised=[]
 for i,(s,k,t) in enumerate(rows):
  if i not in to:revised.append((s,k,t));continue
  if to[i] is not None:revised.append((s,k,to[i]))
 reversed0=[(s,k,t) for i,(s,k,t) in enumerate(rows) if i not in to]
 for p in seq_changes.values():
  reversed0.extend(p['expected_old_records'])
 assert sorted(reversed0,key=lambda r:r[:2])==rows
 return revised,seq_changes
def lexical_support(new,ev):
 return classification(new,ev)[2]=='observed_dictionary_head'
def cap(rows,ack,ev):
 z=C.Counter()
 for _,_,t in rows:z[(*ack,*classification(t,ev))]+=1
 return z
def cut(z):return {k:n for k,n in z.items() if n}
def area(vals):
 cp,ann,initial5,r2dir,blk,r2patch,r3patch=vals;n=blk['block'];sha0=read(initial5/f'st5-{n:04d}.json');sha2=read(r2dir/'stage5'/f'st5-{n:04d}.json')
 f=cp/blk['filename'];u=ann/f'annotations-{n:04d}.jsonl.zst';p=initial5/sha0['patch']['filename'];c=r2dir/'counts'/sha2['counts']['filename']
 assert sha(f)==blk['sha256'] and sha(u)==sha0['stage4_sha256']==sha2['stage4_sha256'] and sha(p)==sha0['patch']['sha256']==sha2['patch']['sha256'] and sha(c)==sha2['counts']['sha256']
 a2=C.defaultdict(list);a3=C.defaultdict(list)
 for q in r2patch:a2[q['document']].append(q)
 for q in r3patch:
  if q['mode'] in ('real_error','boundary_error'):assert q['stage4_annotation_sha256']==sha0['stage4_sha256'] and q['canonical_old_r1_patch_sha256']==sha0['patch']['sha256']
  assert not a2[q['doc_id']]
  a3[q['doc_id']].append(q)
 rules=parser(p);doc=0;seq=hashlib.sha256();old=C.Counter();revised=C.Counter();delta=C.Counter();private=[]
 tostats=C.Counter();before_den=C.Counter();after_den=C.Counter()
 for d,q in zip(base.zlines(f),base.zlines(u),strict=True):
  k=d['id'];assert k==q['id'] and d['sha256']==q['sha256'] and d['source']==q['source'] and d['genre']==q['genre']
  seq.update(k.encode()+b'\n');doc+=1
  rows=[]
  for j,s in enumerate(q['sentences'],1):
   s=en.apply_exact_patches(s,rules.pop((k,j),[]),doc_id=k,sentence_id=j)
   rows.extend((j,o,t) for o,t in enumerate(s,1))
  countkey=(d['source'],d['genre'],folded(k))
  item2=a2.pop(k,[])
  if item2:rows=oldr2(rows,item2)
  cnt=cap(rows,countkey,EV);old.update(cnt)
  if k not in a3:revised.update(cnt);continue
  a=a3.pop(k);nw,changes=edits(d['text'],rows,a)
  for z in changes.values():
   bs=z['expected_old_records'];rv=[z['revised_record']]
   delta.subtract(cap(bs,countkey,EV));delta.update(cap(rv,countkey,EV))
   z.update(block=n,doc_id=k,clean_sha256=d['sha256'])
   private.append(z)
  revised.update(cap(nw,countkey,EV))
 oldref={tuple(x[:-1]):x[-1] for x in base.zlines(c)}
 assert oldref==cut(old) and len(oldref)==sha2['num_counter_rows']
 d1=C.Counter(oldref);d1.update(delta)
 assert not any(v<0 for v in d1.values()) and cut(d1)==cut(revised) and not a2 and not a3 and not rules
 assert seq.hexdigest()==sha2['id_sequence_sha256'] and doc==sha2['post_totals']['documents']==blk['documents'] and len(private)==len(r3patch)
 for key,k in old.items():
  if key[4] not in NONREAL:before_den[key[:3]]+=k
 for key,k in revised.items():
  if key[4] not in NONREAL:after_den[key[:3]]+=k
 assert {tuple(x[:-1]):x[-1] for x in sha2['denominator_by_source_genre_fold']}==dict(before_den)
 mini={'block':n,'fully_replayed_documents':doc,'original_tokens':sum(old.values()),'revised_tokens':sum(revised.values()),
       'original_denominator':sum(before_den.values()),'revised_denominator':sum(after_den.values()),'original_counter_sha256':sha2['counts']['sha256'],
       'exact_patches':sum(x['mode']=='real_error' for x in private),'exact_dev_lemma_replacements':sum(x['mode']=='development_lemma' for x in private),'exact_dev_pos_replacements':sum(x['mode']=='development_pos' for x in private),'exact_merges':sum(x['mode']=='boundary_error' for x in private),'exact_counter_delta_equals_independent_full_replay':True}
 assert mini['original_tokens']-mini['revised_tokens']==2*mini['exact_merges'] and mini['original_denominator']-mini['revised_denominator']==mini['exact_merges']
 for key,cnt in revised.items(): tostats[key[-1]]+=cnt
 tostats.update(documents=doc,tokens=mini['revised_tokens'],denominator=mini['revised_denominator'])
 return n,cut(revised),tostats,after_den,mini,private

def export(q):
 W=q.out; s5=W/'stage5'; co=W/'counts'; W.mkdir(mode=0o700,parents=True,exist_ok=False);s5.mkdir(mode=0o700);co.mkdir(mode=0o700)
 rr,au,ct,axes=load_initial(q.cases,q.decisions); in2=q.r2/'stage5'/'stage5-manifest.json'; m=read(in2)
 assert q.exact_lexical_plan.is_file() and sha(q.exact_lexical_plan)==LEXICAL
 dev=read(q.exact_lexical_plan);assert len(dev)==113 and len({t['doc'] for t in dev})==113
 assert not {t['doc'] for t in dev}&{x['doc_id'] for x in rr}
 for i,d in enumerate(dev,1):
  u=d['expected_old_token'];n=d['revised_token'];assert u[0]==n[0] and u[2:]==n[2:] and u[1]!=n[1] and len(u)==len(n)==8 and d['genre']!='fiction'
  rr.append({'id':f'L{i:03d}','mode':'development_lemma','block':d['block'],'doc_id':d['doc'],'clean_sha':d['clean_sha256'],'exact_span':u[6:8],'surface':u[0],
    'exact_token':[d['sentence'],d['token'],u],'chosen':[n[1],n[2],'keep','keep'],'dual_blind_exact_case_planned':True})
 assert sha(q.exact_poslex_plan)==VERBAL and sha(q.verified_pos_plan)==q.expected_verified_pos_plan_sha256
 poslex=read(q.exact_poslex_plan); pos_all=[]
 for d in read(q.verified_pos_plan):
  j,k,u=d['exact_token'];v=d['new_token'];assert [j,k]==[d['ordinal_sentence'],d['ordinal_token']] and u[6:8]==d['exact_span']==v[6:8]
  assert d['independent_context_verdict']==d['rule_author_context_verdict']==v[2]
  pos_all.append({'expected_old_token':u,'revised_token':v,'genre':d['genre'],'block':d['block'],'doc':d['doc_id'],'sentence':j,'token':k,'clean_sha256':d['clean_sha']})
 assert len(poslex)==3 and len(pos_all)==43
 for i,d in enumerate([*poslex,*pos_all],1):
  u=d['expected_old_token'];n=d['revised_token'];assert u[0]==n[0] and u[5:]==n[5:] and u[2]!=n[2] and len(u)==len(n)==8 and d['genre']!='fiction'
  assert (i<=3 and u[2]=='NOUN' and n[2]=='VERB') or (i>3 and (u[2],n[2]) in {('ADP','SCONJ'),('ADJ','ADV')})
  rr.append({'id':f'P{i:03d}','mode':'development_pos','block':d['block'],'doc_id':d['doc'],'clean_sha':d['clean_sha256'],'exact_span':u[6:8],'surface':u[0],
    'exact_token':[d['sentence'],d['token'],u],'checked_revised_token':n,'chosen':[n[1],n[2],n[3],n[4]],'two_reviewers_exact_case_planned':True})
 assert len({(d['doc_id'],tuple(d['exact_span'])) for d in rr})==183
 assert m['inputs']['lexicon_sha256']==sha(q.lexicon) and len(rr)==183 and sha(q.r2_plan)==R2_PATCH
 m=copy.deepcopy(m); sig=hashval({'scheme':SCHEME,'r2':sha(in2),'decision':sha(q.decisions),'confirmed_exact_lexical_dev_plan':LEXICAL,'reviewed_poslex_plan':VERBAL,'reviewed_contextual_pos_plan':q.expected_verified_pos_plan_sha256,'code':sha(Path(__file__)),'sources_manifest':sha(q.corpus/'clean-manifest.json')})
 m['inputs']=dict(m['inputs'],revision_r3_signature=sig,previous_stage5_sha256=sha(in2));m['signature']=sig
 a2=C.defaultdict(list);a3=C.defaultdict(list); proofs={};priv=[];totals=C.Counter(); patched_ids=set()
 for x in read(q.r2_plan):a2[x['block']].append(x)
 for x in rr:a3[x['block']].append(x)
 full=read(q.corpus/'clean-manifest.json');bl={b['block']:b for b in full['blocks']}
 spec=[(q.corpus,q.annotation,q.r1_stage5,q.r2,bl[i],a2.get(i,[]),r) for i,r in sorted(a3.items())]
 with cf.ProcessPoolExecutor(q.workers,initializer=init,initargs=(q.lexicon,)) as pool:
  for i,new,c0,dd,proof,details in pool.map(area,spec):
   z0=read(q.r2/'stage5'/f'st5-{i:04d}.json')
   pp=co/z0['counts']['filename'];tmp=pp.with_suffix('.partial')
   with zstd.open(tmp,'wb',cctx=zstd.ZstdCompressor(level=7,write_checksum=True)) as w:
    for k,n in sorted(new.items()):w.write(base.dump([*k,n]).encode()+b'\n')
   tmp.rename(pp);proof['revised_counter_sha256']=sha(pp);proofs[i]=proof
   z0.update(inputs_signature=sig,post_totals=dict(c0),denominator_by_source_genre_fold=[[*k,n] for k,n in sorted(dd.items())],num_counter_rows=len(new),
             local_r3_exact_edits=proof['exact_patches'],local_r3_exact_merges=proof['exact_merges'],local_r3_exact_dev_lemmas=proof['exact_dev_lemma_replacements'],local_r3_exact_dev_pos=proof['exact_dev_pos_replacements'])
   z0['counts']['sha256']=proof['revised_counter_sha256'];m['blocks_sha256'][str(i)]['counts']=z0['counts']['sha256']
   base.put_json(s5/f'st5-{i:04d}.json',z0); totals.update(c0)
   assert not({d['id'] for d in details}&patched_ids);patched_ids.update(x['id'] for x in details);priv.extend(details)
   print(base.dump({'stage':'R3_exact_contextual_replay','blocks_ready':len(proofs),'total_affected':len(a3),'block':i}),flush=True)
 for i,b in bl.items():
  z0=read(q.r2/'stage5'/f'st5-{i:04d}.json');R2=q.r2/'stage5'/z0['patch']['filename']
  os.link(R2,s5/R2.name)
  if i in a3:continue
  z0['inputs_signature']=sig;os.link(q.r2/'counts'/z0['counts']['filename'],co/z0['counts']['filename']);base.put_json(s5/f'st5-{i:04d}.json',z0); totals.update(z0['post_totals'])
 pc=W/'R3_ROLLBACK_PRIVATE.json';sealed(pc,priv)
 assert patched_ids=={rr0['id'] for rr0 in rr} and len(priv)==183 and totals['documents']==m['totals']['documents']==111578
 assert m['totals']['tokens']-totals['tokens']==4 and m['totals']['denominator']-totals['denominator']==2
 receipt={'scheme':SCHEME,'opened_control_only_for_diagnosis':True,'new_acceptance_data_accessed':False,'decisions_by_outcome':dict(ct),'initial_axes':dict(axes),'real_occurrence_label_repairs':22,'boundary_merges_applied':2, 'double_blind_dev_exact_lemma_replacements':113,'dual_review_dev_exact_lemma_and_pos_replacements':3,'dual_review_dev_exact_pos_replacements':43,'all_R3_exact_occurrence_operations':183,'reviewed_poslex_plan_sha256':VERBAL,'reviewed_contextual_pos_plan_sha256':q.expected_verified_pos_plan_sha256,'exact_lexical_dev_plan_sha256':LEXICAL,'broad_rule_expansion_performed':False,
  'blocks_replayed_from_canonical_annotation':len(proofs),'blocks_unchanged':len(bl)-len(proofs),'documents':totals['documents'],'previous_denominator':m['totals']['denominator'],'revised_denominator':totals['denominator'],
  'previous_inclusive_token_count':m['totals']['tokens'],'revised_inclusive_token_count':totals['tokens'],'r2_manifest_sha256':sha(in2),'r2_patch_plan_sha256':sha(q.r2_plan),'r3_private_rollback_plan_sha256':sha(pc),
  'raw_corpus_and_document_ids_preserved':True,'before_after_exact_replay_counts_reconciled':True,'corpus_manifest_sha256':sha(q.corpus/'clean-manifest.json'),'checks_by_changed_block':proofs}
 m.update(totals=dict(totals),R3_private_expected_old_overlay_sha256=sha(pc),R3_exact_decisions_sha256=sha(q.decisions),R3_expected_old_overlay_verified=True)
 base.put_json(s5/'stage5-manifest.json',m);receipt['r3_stage5_manifest_sha256']=sha(s5/'stage5-manifest.json')
 sealed(W/'R3_EXACT_APPLICATION_RECEIPT.json',receipt);sealed(W/'R3_CASE_DECISIONS_PUBLIC.json',list(au.values()))
 print(base.dump({k:v for k,v in receipt.items() if k!='checks_by_changed_block'}),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('cases','decisions','r1-stage5','r2','r2-plan','corpus','annotation','lexicon','exact-lexical-plan','exact-poslex-plan','verified-pos-plan','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--workers',type=int,default=5);p.add_argument('--expected-verified-pos-plan-sha256',required=True);export(p.parse_args())

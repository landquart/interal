#!/usr/bin/env python3
"""Pair blind reference labels against fixed R1/R2; source excerpts and addresses stay private."""
from __future__ import annotations
import argparse,collections as C,concurrent.futures as cf,hashlib,itertools,json,math,random,unicodedata
from pathlib import Path
from lock_blind_r2 import A,FRAME_SHA,GENRES,h,sha,read,put,SEED,R1_EXPORT_SHA,R2_EXPORT_SHA,R2_PATCH_SHA
POS=set("ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X".split())
DIMS=('lemma','upos','joint','exact_word_span','exact_opportunity_segmentation','all_lemmas_at_opportunity','all_UPOS_at_opportunity','all_joint_at_opportunity')
M=tuple(k for k in DIMS if 'opportunity' not in k)
LOCK="c55f91294c739dccef62b345ff788cd4efb0664948150ab7853c2edaf805f58a"
BOOT_SEED=286115127
N_BOOT=6000

def nlemma(x):
 return unicodedata.normalize("NFC",x).strip().lower().translate(str.maketrans({"’":"'","‘":"'","‐":"-","‑":"-"}))

def check_labels(path,packet):
 by={q['id']:q for q in packet}
 met={}
 for line in path.read_text().splitlines():
  k,text=line.split('\t',1);assert k not in met and k in by and text
  if text.startswith('?'):
   assert len(text)<=180
   met[k]=None;continue
  q=by[k];a,b=q['relative_target'];out=[]
  for t in text.split(';'):
   w=t.split('|'); x,y=0,b-a
   if len(w)==3: x,y=map(int,w.pop(0).split(':'))
   assert len(w)==2,(path.name,k,'annotation field count')
   ll,pp=nlemma(w[0]),w[1].strip()
   assert (ll and pp in POS and 0<=a+x<a+y<=len(q['text']) and x<b-a and y>0 and q['text'][a+x:a+y].strip() and
           (not out or out[-1][1]<=x)),(path.name,k,'bad lemma, POS, or spans')
   out.append((x,y,ll,pp))
  met[k]=tuple(out)
 assert set(met)==set(by),(path.name,len(met),len(by),'lost/foreign IDs')
 return met

def data(run,partial=False):
 lockf=run/'SELECTION_LOCK.json'; assert sha(lockf)==LOCK
 lock=read(lockf); loca=run/'private-selection.json'; assert sha(loca)==lock['selection_locator_sha256']; loc=read(loca)
 annotations={k:{} for k in loc}; items={}; files={}
 for ch,ps in lock['blind_packets_sha_and_sizes'].items():
  for i,(name,chk,n) in enumerate(ps,1):
   p=run/'packets'/ch/name; assert sha(p)==chk
   packet=read(p);assert len(packet)==n
   for v in packet:
    k=v['id']; assert ch in loc[k]['blind_reviewers']
    if k in items:assert items[k]==v
    items[k]=v
   q=p.parent/f'labels-{i:02d}.tsv'
   if not q.is_file():
    if partial:continue
    raise FileNotFoundError(q)
   for k,v in check_labels(q,packet).items():
    assert ch not in annotations[k]
    annotations[k][ch]=v
   files[ch+str(i)]=sha(q)
 assert set(items)==set(loc)
 return loc,annotations,items,files,lock

def kind(arr,idx):
 return tuple(tuple(r[i] for i in idx) for r in arr)
def make_tiebreak(run):
 loc,ann,items,files,lock=data(run)
 todo={k for k,rs in ann.items() if not (None not in rs.values() and len(set(rs.values()))==1)}
 slots={ch:[] for ch in A}; m={}
 for k in sorted(todo,key=lambda k:h(SEED+'\\0blind-third'+k)):
  left=set(A)-set(ann[k]); ch=min(left,key=lambda ch:(len(slots[ch]),h(SEED+k+ch)))
  slots[ch].append(items[k]);m[k]=ch
 tb=run/'THIRD_LOCK_PRIVATE.json'; out=[]
 for ch,rows in slots.items():
  if not rows:continue
  assert len({q['id'] for q in rows})==len(rows)
  p=run/'packets'/ch/'packet-third.json';put(p,rows);out.append([ch,p.name,sha(p),len(rows)])
 put(tb,{'packets':out,'owners':m,'first_review_sha':files,'predictions_not_consulted':True})
 print({'first_round':len(items),'third_round':len(todo),'allocations':{k:len(v) for k,v in slots.items()},'third_lock_sha256':sha(tb)})

def freeze_reference(run):
 loc,ann,items,files,lock=data(run); t=run/'THIRD_LOCK_PRIVATE.json';tb=read(t)
 assert files==tb['first_review_sha']; other={}; final={};review=C.defaultdict(C.Counter); digest={}
 for ch,name,ss,nn in tb['packets']:
  p=run/'packets'/ch/name; assert sha(p)==ss; rr=read(p); assert len(rr)==nn
  q=p.parent/'labels-third.tsv'; votes=check_labels(q,rr);digest[ch]=sha(q)
  for k,v in votes.items():
   assert k not in other and ch in A and ch not in ann[k] and ch==tb['owners'][k]
   other[k]=v
 assert set(other)==set(tb['owners'])
 for k,rs in ann.items():
  assert len(rs)==2
  x,y=rs.values()
  c=review[loc[k]['genre']]
  c['preliminary_opportunities']+=1
  c['initial_reviewer_abstention_votes']+=(x is None)+(y is None)
  c['initial_nonabstaining_pairs']+=(x is not None and y is not None)
  c['first_two_agree_spans']+=bool(x and y and kind(x,(0,1))==kind(y,(0,1)))
  c['first_two_agree_spans_and_lemma']+=bool(x and y and kind(x,(0,1,2))==kind(y,(0,1,2)))
  c['first_two_agree_spans_and_UPOS']+=bool(x and y and kind(x,(0,1,3))==kind(y,(0,1,3)))
  c['first_two_agree_full_labels']+=bool(x and y and x==y)
  v=[x,y]
  if k in other:
   v.append(other[k]);c['third_blind_votes']+=1;c['third_abstentions']+=bool(other[k] is None)
  else:assert x is not None and x==y
  votes=C.Counter(e for e in v if e)
  q=[e for e,w in votes.items() if w>=2]
  assert len(q)<=1
  final[k]=q[0] if q else None
  c['positions_with_majority_reference']+=bool(q)
  c['positions_unresolved']+=not q
  c['majority_gold_syntactic_words']+=len(q[0]) if q else 0
  c['resolved_after_blind_third']+=bool(q and k in other)
 ag=C.Counter()
 for c in review.values():ag.update(c)
 report={'all_rows_double_read':True,'strict_2_of_3_entire_span_lemma_UPOS_sequence':True,'same_model_family_reviewers':True,'distinct_reviewer_count':len(A),'human_judgments_received':False,
  'raw_reviewer_votes':{**ag,'total_votes':2*len(ann)+len(other)},
  'by_genre':review,'first_round_labels_sha256':files,'third_round_labels_sha256':digest,'preprediction_third_lock_sha256':sha(t)}
 p=run/'reference-private.json';put(p,final); report['frozen_reference_sha256']=sha(p)
 put(run/'REFERENCE_LOCK.json',report); print(dict(sorted(ag.items())))

def identity_checks(selected,all_loc,patches,exclusions):
 targets={(x['doc_id'],*x['absolute_preliminary_word']) for x in selected.values()}; docs={t[0] for t in targets}
 assert len(targets)==len(selected)
 def patchhit(pt):
  return any(d==pt['document'] and lo<pt['end'] and hi>pt['start'] for d,lo,hi in targets)
 hits=[p for p in patches if patchhit(p)]; doc_hits=docs&{p['document'] for p in patches}
 sets={}
 for name,ids in exclusions.items():
  intersection=docs&ids
  sets[name]={'excluded_documents_available_for_check':len(ids),'document_overlap':len(intersection)}
  assert not intersection,(name,'independence violated')
 frame_docs={r['doc_id'] for r in all_loc.values()}
 return {'exact_patch_plan_count':len(patches),'patches_with_exact_or_overlapping_addresses_on_sample':len(hits),
  'number_of_R2_patched_documents_in_model_sample':len(doc_hits),'number_of_prior_review_documents_in_sample':sets,
  'preliminary_positions_still_model_unseen_in_frame_excluding_reviewed_documents':sum(x['doc_id'] not in docs for x in all_loc.values()),
  'documents_still_model_unseen_in_frame':len(frame_docs-docs),
  'fiction_documents_in_frame_not_seen_in_this_diagnostic':len({r['doc_id'] for r in all_loc.values() if r['genre']=='fiction'}-docs)}
 
def row_worker(x):
 corpus,ann,st5,blk,loc,visible,patches,generic_pilot_hashes=x
 import stage1_build as base
 import english_context_patches as en
 from verify_stage7 import parser
 n=blk['block'];c=corpus/blk['filename'];u=ann/f'annotations-{n:04d}.jsonl.zst'
 pr=read(st5/f'st5-{n:04d}.json');p=st5/pr['patch']['filename']
 assert base.strong(c)==blk['sha256'] and base.strong(u)==pr['stage4_sha256'] and base.strong(p)==pr['patch']['sha256']
 idx=C.defaultdict(list); bypat=C.defaultdict(dict)
 for k,q in loc.items():idx[q['doc_id']].append(k)
 for q in patches:
  assert q['block']==n and q['canonical_annotation_block_sha']==pr['stage4_sha256'] and q['baseline_patch_block_sha']==pr['patch']['sha256']
  kk=(q['document'],q['ordinal_sentence']); ordinal=q['ordinal_token']; assert ordinal not in bypat[kk]
  bypat[kk][ordinal]=q
 rule=parser(p); ans={}; used=set()
 for raw,tag in zip(base.zlines(c),base.zlines(u),strict=True):
  d=raw['id'];assert d==tag['id'] and raw['sha256']==tag['sha256']
  if d not in idx:continue
  assert raw["original_text_sha256"] not in generic_pilot_hashes
  source=raw['text']; rr=[]; ss=[]
  for j,seq in enumerate(tag['sentences'],1):
   r1=en.apply_exact_patches(seq,rule.get((d,j),[]),doc_id=d,sentence_id=j);r2=list(r1)
   for ordinal,e in bypat.pop((d,j),{}).items():
    i=ordinal-1;old=r2[i];new=e['revised_token']
    assert old==e['expected_old_token'] and old[0]==new[0] and old[5:]==new[5:] and raw['sha256']==e['clean_document_sha256']
    r2[i]=new;assert e['id'] not in used;used.add(e['id'])
   rr.extend(r1);ss.extend(r2)
  assert len(rr)==len(ss)
  for k in idx[d]:
   i=loc[k];r=visible[k];a,b=i['absolute_preliminary_word'];l=i['context_start']; context=source[l:l+len(r['text'])]
   assert i['raw_text_sha256']==raw['sha256'] and i['genre']==raw['genre'] and h(context)==i['context_sha256'] and context==r['text'] and r['surface']==source[a:b]
   a1=[];a2=[]
   for r1,r2 in zip(rr,ss,strict=True):
    assert r1[0]==r2[0] and r1[6:8]==r2[6:8]
    f,z=r1[6:8]
    if f<b and z>a:
     a1.append([f-a,z-a,nlemma(r1[1]),r1[2]]);a2.append([f-a,z-a,nlemma(r2[1]),r2[2]])
   assert len(set((a,b) for a,b,*_ in a1))==len(a1)
   ans[k]=[a1,a2]
 assert set(ans)==set(loc) and not bypat
 return n,ans,used

def categorical(gold,test):
 spans={(a,b):(l,p) for a,b,l,p in test}
 gm={(a,b):(l,p) for a,b,l,p in gold}; assert len(gm)==len(gold)
 ok=C.Counter()
 errors=C.Counter()
 for a,b,l,p in gold:
  r=spans.get((a,b))
  if r is None:
   errors['boundary']+=1; continue
  lm=r[0]==l; up=r[1]==p
  ok.update({'exact_word_span':1,'lemma':int(lm),'upos':int(up),'joint':int(lm and up)})
  if not(lm and up):errors['both' if not lm and not up else 'lemma_only' if not lm else 'upos_only']+=1
 whole=set(spans)==set(gm)
 ok.update({'exact_opportunity_segmentation':int(whole),
  'all_lemmas_at_opportunity':int(whole and ok['lemma']==len(gold)),
  'all_UPOS_at_opportunity':int(whole and ok['upos']==len(gold)),
  'all_joint_at_opportunity':int(whole and ok['joint']==len(gold))})
 return ok,errors

def decisions(gold,guess1,guess2,c):
 out=[categorical(gold,q) for q in (guess1,guess2)]
 for i,(ok,e) in enumerate(out,1):
  for k,v in ok.items():c[f'R{i}_{k}']+=v
  for k in ('boundary','lemma_only','upos_only','both'):c['R'+str(i)+'_error_'+k]+=e[k]
 ref={(a,b):(l,p) for a,b,l,p in gold}; t=[{(a,b):(l,p) for a,b,l,p in q} for q in (guess1,guess2)]
 for k in DIMS:
  if k in M:
   rows=[(d in t[j] and (k=='exact_word_span' or (t[j][d]==p if k=='joint' else t[j][d][int(k=='upos')]==p[int(k=='upos')]))) for d,p in ref.items() for j in (0,1)]
   for x,y in zip(rows[::2],rows[1::2],strict=True):c[f'{k}_paired_'+('both_correct' if x and y else 'R1_only' if x else 'R2_only' if y else 'both_wrong')]+=1
  else:
   x,y=[ok[k] for ok,_ in out];c[f'{k}_paired_'+('both_correct' if x and y else 'R1_only' if x else 'R2_only' if y else 'both_wrong')]+=1
 assert sum(out[0][1].values())==len(gold)-out[0][0]['joint'] and sum(out[1][1].values())==len(gold)-out[1][0]['joint']

def summary(d):
 def r(x):return round(x,6)
 p={}; stats={}
 for k in DIMS:
  N=d['majority_reference_words' if k in M else 'resolved_opportunities']
  z=[r(100*d[f'R{i}_{k}']/N) if N else None for i in (1,2)]
  p[k]=z; v={x:d[f'{k}_paired_{x}'] for x in ('both_correct','both_wrong','R1_only','R2_only')}; assert math.isclose(sum(v.values()),N,abs_tol=1e-8)
  stats[k]={'R1_correct':r(d[f'R1_{k}']),'R2_correct':r(d[f'R2_{k}']),'base':r(N),'R1_percent':z[0],'R2_percent':z[1], 'paired_counts':{k:r(x) for k,x in v.items()},
   'R2_minus_R1_percentage_points':None if None in z else r(z[1]-z[0])}
  if k not in M:
   d0=d['drawn_opportunities']
   stats[k]['R1_unresolved_adverse_and_favorable_percent_over_all_drawn']=[r(100*d[f'R1_{k}']/d0),r(100*(d[f'R1_{k}']+d0-N)/d0)] if d0 else None
   stats[k]['R2_unresolved_adverse_and_favorable_percent_over_all_drawn']=[r(100*d[f'R2_{k}']/d0),r(100*(d[f'R2_{k}']+d0-N)/d0)] if d0 else None
 return {'opportunities_drawn':r(d['drawn_opportunities']),'opportunities_resolved':r(d['resolved_opportunities']),'opportunities_unresolved':r(d['drawn_opportunities']-d['resolved_opportunities']),
       'reference_words':r(d['majority_reference_words']), 'metrics':stats,
       'exclusive_strict_reference_word_error_counts':{f'R{i}':{k:r(d[f'R{i}_error_{k}']) for k in ('boundary','lemma_only','upos_only','both')} for i in (1,2)}} 

def boot(bydocs,weights):
 import numpy as np
 rng=np.random.default_rng(BOOT_SEED); cols=['drawn_opportunities','resolved_opportunities','majority_reference_words',*[f'R{i}_{k}' for k in DIMS for i in (1,2)]]
 def ar(c):return np.array([c[key] for key in cols],dtype=float)
 def rescale(m,w):
  return np.multiply(m,w/m[:,[0]])
 B=np.zeros((N_BOOT,len(cols))); each={}
 for g in sorted(GENRES):
  cs=bydocs[g]; a=np.stack([ar(cs[k]) for k in sorted(cs)])
  if g=='fiction':B+=rescale(a.sum(axis=0)[None,:],weights[g]);continue
  choices=rng.integers(len(a),size=(N_BOOT,len(a)));cnt=rescale(a[choices].sum(axis=1),weights[g]); each[g]=cnt;B+=cnt
 def intervals(mat):
  q={}
  for n,k in enumerate(DIMS):
   den=mat[:,2 if k in M else 1]
   a=100*mat[:,3+2*n]/den; b=100*mat[:,4+2*n]/den
   assert np.isfinite(a).all() and np.isfinite(b).all()
   q[k]={'R1_95_range':list(np.round(np.quantile(a,[.025,.975]),6)), 'R2_95_range':list(np.round(np.quantile(b,[.025,.975]),6)),
     'paired_delta_95_range_conditional_on_observed_patches':list(np.round(np.quantile(b-a,[.025,.975]),6))}
  return q
 def points(mat):
  c=C.Counter(dict(zip(cols,mat,strict=True)))
  return {k:[round(100*c[f'R{i}_{k}']/c['majority_reference_words' if k in M else 'resolved_opportunities'],6) for i in (1,2)] for k in M}
 f=bydocs['fiction']
 # Baseline non-fiction sum is exact observed weighted data (not the bootstrap mean).
 observed_nf=sum((ar(sum(cs.values(),C.Counter())) for g,cs in bydocs.items() if g!='fiction'),np.zeros(len(cols)))
 af=np.stack([ar(f[d]) for d in sorted(f)]); total=af.sum(axis=0)
 trials=total[None,:]-af; reset=rescale(trials,weights['fiction'])
 f0=[points(z) for z in reset]; cf0=[points(observed_nf+z) for z in reset]
 def envelope(tr):
  return {k:{f'R{i+1}_min_max':[min(m[k][i] for m in tr),max(m[k][i] for m in tr)] for i in (0,1)} for k in M}
 return {'replications':N_BOOT,'seed':BOOT_SEED,'resampling':'Each non-fiction genre resamples its observed whole documents with replacement; in each replicate weights recalibrated to original frame genre quotas; fiction fixed. Descriptive 95% resampling ranges, not human or population certainties. No fiction inference from six books alone.',
  'combined_conditional_on_six_fiction_documents':intervals(B),'nonfiction_combined':intervals(sum(each.values(),np.zeros_like(B))),
  'by_nonfiction_genre':{g:intervals(x) for g,x in each.items()},
  'leave_one_fiction_document_fixed_cluster_sensitivity_ranges':{'fiction':envelope(f0),'combined':envelope(cf0)}}

def run(q):
 loc,_,vv,_,locked=data(q.run); lockr=read(q.run/'REFERENCE_LOCK.json'); rp=q.run/'reference-private.json'
 assert sha(rp)==lockr['frozen_reference_sha256'];ref=read(rp);assert set(ref)==set(loc)
 assert sha(q.frame/'selection-lock.json')==FRAME_SHA and sha(q.corpus/'clean-manifest.json')==locked['clean_source_manifest_sha256']
 assert sha(q.patch_plan)==R2_PATCH_SHA and sha(q.r1_export)==R1_EXPORT_SHA and sha(q.r2_export)==R2_EXPORT_SHA
 pp=read(q.patch_plan)
 excluded={'original_800_diagnostic':{x['doc_id'] for x in read(q.old).values()},
           'independent_expanded_development':{x['doc_id'] for x in read(q.extra).values()},
           'prior_frequency_strata_review':{x['opaque_ref'][0] for x in read(q.prior).values()}}
 all_loc=read(q.frame/'positions-private.json')
 assert sha(q.frame/'positions-private.json')==read(q.frame/'selection-lock.json')['positions_private_sha256']
 for k,x in loc.items():
  assert {u:x[u] for u in all_loc[x['frame_id']]}==all_loc[x['frame_id']]
 dev=read(q.dev); assert dev['corpus_manifest_sha256']==locked['clean_source_manifest_sha256'] and dev['sources'].startswith('stage2 disjoint fold 2 ')
 for name,x,n in dev['packets']:
  assert sha(q.dev.parent/name)==x and len(read(q.dev.parent/name))==n
 from draw_pilot import key as dig
 assert all(dig('en-mixed-2026-holdout',r['doc_id'])%5==0 for r in loc.values())
 frame_lock=read(q.frame/'selection-lock.json')
 assert sha(q.old)==frame_lock['old_main_exclusion_bound'] and sha(q.extra)==frame_lock['expanded_dev_exclusion_bound'] and sha(q.prior)==frame_lock['old_small_pilot_exclusion_bound']
 pil=read(q.pilot/'lock.json'); generic=set()
 for r in pil['files']:
  name,x,n=r['file'],r['sha256'],r['contexts']
  u=q.pilot/name; assert sha(u)==x and len(read(u))==n;generic.update(p['document_sha256'] for p in read(u))
 ident=identity_checks(loc,all_loc,pp,excluded)
 ident.update({'small_model_development_selected_fold':2,'new_control_fold':0,'generic_pilot_distinct_original_text_hashes_checked':len(generic),'generic_pilot_text_hash_overlap':0})
 by=C.defaultdict(dict); bypp=C.defaultdict(list)
 for k,r in loc.items():by[r['block']][k]=r
 for t in pp:
  if t['document'] in {r['doc_id'] for r in by.get(t['block'],{}).values()}:bypp[t['block']].append(t)
 clean=read(q.corpus/'clean-manifest.json')
 args=[(q.corpus,q.annotation,q.stage5,m,by[m['block']],{k:vv[k] for k in by[m['block']]},bypp[m['block']],generic) for m in clean['blocks'] if by[m['block']]]
 pred={}; patch_used=set()
 with cf.ProcessPoolExecutor(q.workers) as pool:
  for block,ret,pa in pool.map(row_worker,args):
   assert not(set(pred)&set(ret) or patch_used&pa);pred.update(ret);patch_used.update(pa)
 assert set(pred)==set(ref)==set(loc)
 public={'protocol':'Frozen paired R1/R2 occurrence diagnostic with two-plus-tiebreak model readers; not a human benchmark',
  'parent_frame_sha256':FRAME_SHA,'registered_design_sha256':LOCK,'frozen_reference_sha256':sha(rp),'references_lock_sha256':sha(q.run/'REFERENCE_LOCK.json'),
  'sample_size':len(loc),'source_document_clusters':len({r['doc_id'] for r in loc.values()}),'checked_annotation_blocks':len(args),'join_failures':0,'raw_context_or_position_exposed_in_release':False,
  'paired_address_checks':{**ident,'exact_patches_verified_and_applied_in_sampled_documents_replay':len(patch_used),
   'positions_with_changed_predictions_on_intersecting_spans':sum(x!=y for x,y in pred.values()),
   'R1_R2_boundary_changes_on_sample':sum(kind(x,(0,1))!=kind(y,(0,1)) for x,y in pred.values())}}
 raw=C.defaultdict(C.Counter); weighted=C.defaultdict(C.Counter); bydocs=C.defaultdict(lambda:C.defaultdict(C.Counter))
 for k,(p1,p2) in pred.items():
  j=loc[k];g=j['genre'];doc=j['doc_id'];w=j['inclusion_weight_for_frame_positions']
  x=C.Counter(drawn_opportunities=1)
  if ref[k]:
   x.update({'resolved_opportunities':1,'majority_reference_words':len(ref[k])});decisions(ref[k],p1,p2,x)
  raw[g].update(x); y={k:w*xx for k,xx in x.items()};weighted[g].update(y);bydocs[g][doc].update(y)
 r=read(q.frame/'selection-lock.json')
 assert all(math.isclose(weighted[g]['drawn_opportunities'],r['word_quota_by_genre'][g]) for g in GENRES)
 public['same_family_model_agreement']={k:v for k,v in lockr.items() if k not in ('first_round_labels_sha256','third_round_labels_sha256')}
 public['raw_unweighted_overall']=summary(sum(raw.values(),C.Counter()))
 public['weighted_to_preliminary_frame_by_sampling_design']=summary(sum(weighted.values(),C.Counter()))
 public['raw_nonfiction']=summary(sum((z for g,z in raw.items() if g!='fiction'),C.Counter()))
 public['by_genre_unweighted']={k:summary(v) for k,v in sorted(raw.items())}
 public['fiction_reweighted_by_locked_book_sizes']=summary(weighted['fiction'])
 public['intervals']=boot(bydocs,r['word_quota_by_genre'])
 public['limitations']=[
  'A new model comparison cannot certify 99%/98% against independent human annotations.',
  'Consensus over whole cases avoids silently choosing one reader where models differ. It can select easy cases; unresolved opportunity-level bounds should be read alongside the resolved-word scores.',
  'Agent models share their model family, learned tendencies and UD prompt. They have separate contexts and votes, not independent human gold.',
  'No corpus-wide effect or equivalence claim from zero applicable patches. R2 modifies only exact known addresses; the new documents were excluded by construction.',
  'Six fiction documents, sampled equally then reweighted within the fixed frame, cannot characterize the whole fiction register.',
  'One selected preliminary opportunity can contain multiple syntactic word units; use counts and denominators explicit for each metric.',
 ]
 put(q.out,public)
 print({'n':len(loc),'reference_lock':lockr['raw_reviewer_votes'],'raw_lemma':public['raw_unweighted_overall']['metrics']['lemma'],'raw_upos':public['raw_unweighted_overall']['metrics']['upos'],
        'pairing':public['paired_address_checks'],'blinded_result_sha256':sha(q.out)})
def command():
 p=argparse.ArgumentParser()
 s=p.add_subparsers(dest='cmd',required=True)
 for name in ('progress','third','reference','score'):
  a=s.add_parser(name);a.add_argument('--run',type=Path,required=True)
  if name=='score':
   for k in ('frame','corpus','annotation','stage5','patch-plan','r1-export','r2-export','old','extra','prior','dev','pilot','out'):a.add_argument('--'+k,type=Path,required=True)
   a.add_argument('--workers',type=int,default=5)
 q=p.parse_args()
 if q.cmd=='third':make_tiebreak(q.run)
 elif q.cmd=='reference':freeze_reference(q.run)
 elif q.cmd=='score':run(q)
 else:
  _,ann,_,files,_=data(q.run,partial=True)
  print({'files_received':len(files),'individual_votes':sum(map(len,ann.values())),'opportunities_already_double_read':sum(len(v)==2 for v in ann.values())})
if __name__=='__main__':command()

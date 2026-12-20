#!/usr/bin/env python3
"""Lock a new double-blind diagnostic slice before any reviewers or predictions access it."""
import argparse,collections,hashlib,json,random
from pathlib import Path
SEED="interal-en-mixed-R1R2-model-blind-v3-570-20261220"
FRAME_SHA="33907c5c26f3c89f575869703643920e31205f9e210cd616a279de18ab9ee915"
R1_SHA="0ceb742c1ac263a174d3ad58663072ad153ac5b9"
R2_SHA="2dae6225a03a7cd37bb917c0e28ea8135b81a59f"
R1_EXPORT_SHA="43d3daabc3d53ae8d25e25d0e2553961132ba11e108b55258c5f5d4ef795564f"
R2_EXPORT_SHA="6cb014a957550cf3e2a5b48f85cc16b9730fda338707955104e7823fe418b8e8"
R2_PATCH_SHA="79cfa61e9e84b67aaf3443800e8e3abcb392022060f20ec51ee97fb3c481f876"
GENRES={"blog":120,"conversation":36,"encyclopedia":60,"fiction":30,"forum":120,"journalism":48,"news":120,"speech":36}
A='ABCDE'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def h(t):return hashlib.sha256(t.encode()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf-8') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def chooser(k):return random.Random(int(h(SEED+"\0"+k),16))
def lock(frame,out):
 assert sha(frame/'selection-lock.json')==FRAME_SHA
 m=read(frame/'selection-lock.json'); p=frame/'positions-private.json'
 assert sha(p)==m['positions_private_sha256'] and m['word_opportunities']==4000
 q=read(p); keys=set(); by=collections.defaultdict(list); books=collections.defaultdict(list); allv={}
 for f,s,n in m['review_packets']:
  it=frame/f;assert sha(it)==s;rr=read(it);assert len(rr)==n
  for r in rr:
   k=r['case'];j=q[k];assert k not in keys and j['genre']==r['genre'] and h(r['text'])==j['context_sha256']
   off=j['context_start'];a,b=r['relative_target']
   assert [a+off,b+off]==j['absolute_preliminary_word'] and r['text'][a:b]==r['surface']
   g=r['genre'];keys.add(k);by[g].append(k);allv[k]=r
   if g=='fiction':books[j['doc_id']].append(k)
 assert keys==set(q) and set(GENRES)==set(by) and m['word_quota_by_genre']=={g:len(v) for g,v in by.items()}
 assert len(books)==6 and all(len(v)>=5 for v in books.values())
 chosen=[]
 for g,nn in sorted(GENRES.items()):
  if g!='fiction':
   for k in chooser(g).sample(sorted(by[g]),nn):chosen.append((k,len(by[g])/nn))
 for d,bb in sorted(books.items()):
  for k in chooser(d).sample(sorted(bb),5):chosen.append((k,len(bb)/5))
 assert len({k for k,_ in chosen})==len(chosen)==570
 chooser('interleave').shuffle(chosen)
 out.mkdir(mode=0o700,parents=True,exist_ok=True)
 blind=out/'packets';blind.mkdir(mode=0o700)
 private={}; packets={i:[] for i in A}; hist=collections.defaultdict(set)
 for x,(k,wt) in enumerate(chosen,1):
  visible=f'B{x:03d}';r=allv[k]; z={k1:v1 for k1,v1 in r.items() if k1!='case'}
  z['id']=visible; group=(x-1)%5; owners=[A[group],A[(group+1)%5]]
  private[visible]={**q[k],'frame_id':k,'inclusion_weight_for_frame_positions':wt,'blind_reviewers':owners}
  hist[r['genre']].add(q[k]['doc_id'])
  for ch in owners:packets[ch].append(z)
 lock_packets={}
 for ch,rr in packets.items():
  assert len(rr)==228
  chooser('review-'+ch).shuffle(rr)
  d=blind/ch;d.mkdir(mode=0o700)
  files=[]
  for i,s in enumerate(range(0,len(rr),38),1):
   f=d/f'packet-{i:02d}.json'
   put(f,rr[s:s+38]);files.append([f.name,sha(f),len(rr[s:s+38])])
  lock_packets[ch]=files
 loc=out/'private-selection.json';put(loc,private)
 public={
  'scope':'frozen R1 vs R2 paired, new model diagnostic, no rule tuning or human acceptance',
  'parent_frame_sha256':FRAME_SHA,'clean_source_manifest_sha256':m['source_manifest_sha256'],'seed':SEED,'selection_locator_sha256':sha(loc),
  'R1_experimental_commit':R1_SHA,'R2_experimental_commit':R2_SHA,'R1_frequency_json_sha256':R1_EXPORT_SHA,'R2_frequency_json_sha256':R2_EXPORT_SHA,
  'R2_addressed_patch_plan_sha256':R2_PATCH_SHA,'preliminary_opportunities':len(chosen),'fixed_stratum_sample_sizes':GENRES,
  'unique_document_clusters_by_genre':{g:len(v) for g,v in sorted(hist.items())},
  'unique_document_clusters_total':len(set().union(*hist.values())),'frame_position_weights_by_genre':m['word_quota_by_genre'],
  'fiction_cluster_sizes_in_locked_frame_descending':sorted(map(len,books.values()),reverse=True),
  'fiction_policy':'six clusters from the source frame, five independently sampled positions per cluster; each cluster reweighted to its share of the 400 fiction opportunities in the frame; no population inference for English fiction',
  'nonfiction_policy':'simple random sampling without replacement inside each of seven genre strata of the already locked isolated frame; 15% for each non-fiction stratum; no perfect tagger candidates used, no primary predictions accessed',
  'blind_reviewers':'five separate same-family model instances; two context/coordinate-only fixed graders per position, no predictions, no release values or external transfer; third independent instance only for disagreement or abstention, also blind to other labels',
  'rubric':'English Universal Dependencies lexical word units + lemma + UPOS; normalized NFC, lowercase, curly apostrophe and non-breaking hyphen canonicalization (same as prior audit), exact source-codepoint span; a third independent vote can establish whole-sequence 2-of-3 agreement, else unresolved',
  'metrics':'gold-unit lemma/UPOS/joint exact matches (missing spans are failures); compare set of gold versus predicted spans at opportunity level; paired four-way per metric, agreement/checkpoint; separate unresolved review coverage and adverse opportunity-level bounds; bootstrap by whole documents in each non-fiction genre, no generalizable fiction CI, fixed observed fiction clusters for combined results and report leave-one-fiction-document sensitivity',
  'blind_packets_sha_and_sizes':lock_packets,'human_validation':False,'frozen_before_rating_or_joining_predictions':True,
  'production_and_associative_index_unchanged':True,
 }
 put(out/'SELECTION_LOCK.json',public)
 print({k:public[k] for k in ['preliminary_opportunities','unique_document_clusters_by_genre','unique_document_clusters_total','fiction_cluster_sizes_in_locked_frame_descending','selection_locator_sha256']})
 print('lock',sha(out/'SELECTION_LOCK.json'))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--frame',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 x=p.parse_args();lock(x.frame,x.out)

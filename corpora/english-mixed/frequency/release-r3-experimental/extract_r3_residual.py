#!/usr/bin/env python3
"""Open a completed blind diagnostic; never opens the next acceptance sample."""
import argparse,collections as C,concurrent.futures as cf,hashlib,unicodedata,json
from pathlib import Path
import stage1_build as base
import english_context_patches as en
from verify_stage7 import parser,pair_str
def norm(x):return pair_str(x)
def read(p):return json.loads(p.read_bytes())
def write(p,x):
 with p.open('x') as q:q.write(base.dump(x)+'\n')
def readblock(vals):
 clean,ann,st5,spec,positions=vals
 n=spec['block']; r=read(st5/f'st5-{n:04d}.json'); f=clean/spec['filename'];u=ann/f'annotations-{n:04d}.jsonl.zst';p=st5/r['patch']['filename']
 assert base.strong(f)==spec['sha256'] and base.strong(u)==r['stage4_sha256'] and base.strong(p)==r['patch']['sha256']
 idx=C.defaultdict(list);received=set(); out={}
 for i,(l,q) in positions.items():idx[l['doc_id']].append((i,l,q))
 rules=parser(p)
 for d,a in zip(base.zlines(f),base.zlines(u),strict=True):
  assert d['id']==a['id'] and d['sha256']==a['sha256']
  did=d['id'];sel=idx.get(did)
  if not sel:continue
  t=d['text'];sent=[en.apply_exact_patches(ss,rules.get((did,j),[]),doc_id=did,sentence_id=j) for j,ss in enumerate(a['sentences'],1)]
  allw=[(j,k,w) for j,s in enumerate(sent,1) for k,w in enumerate(s,1)]
  for i,l,q in sel:
   f0,z0=l['absolute_preliminary_word']; found={}
   assert d['sha256']==l['raw_text_sha256'] and d['genre']==l['genre'];received.add(i)
   overlap=[(j,k,w) for j,k,w in allw if w[6]<z0 and w[7]>f0]
   for f,z,ll,pp in q:
    fa,za=f+f0,z+f0
    exact=[(j,k,w) for j,k,w in overlap if w[6]==fa and w[7]==za]
    assert len(exact)<=1
    m=exact[0][2] if exact else None
    if m is None:kind='boundary'
    else:
     equal_lemma,equal_pos=[x==y for x,y in zip(norm(m[1:3]),(ll,pp),strict=True)]
     if equal_lemma and equal_pos:continue
     kind='upos_only' if equal_lemma else 'lemma_only' if equal_pos else 'both'
    lead=max(0,fa-156);tail=min(len(t),za+156)
    while lead>0 and t[lead-1].isalnum():lead-=1
    while tail<len(t) and t[tail].isalnum():tail+=1
    ctx=t[lead:tail]; fr=fa-lead; zz=za-lead
    y={'control_case':i,'genre':d['genre'],'source':d['source'],'block':n,'doc_id':did,'clean_sha':d['sha256'],'exact_span':[fa,za],'local_span':[fr,zz],'local_context':ctx,'surface':t[fa:za],
     'gold':[ll,pp],'baseline':m[1:3] if m else None,'kind':kind,'intersecting_tokens':overlap,'exact_token':exact[0] if exact else None,'stage4_annotation_sha256':r['stage4_sha256'],'canonical_old_r1_patch_sha256':r['patch']['sha256']}
    out[(i,f,z)]=y
 assert received==set(positions)
 return out
def main(q):
 m=q.review/'run';r=read(m/'REFERENCE_LOCK.json');l=read(m/'private-selection.json');h=read(m/'reference-private.json')
 assert base.strong(m/'reference-private.json')==r['frozen_reference_sha256']
 assert base.strong(q.review/'AGGREGATES.json')=='db1defc64e225f86822515d1eb1cfd3e9ca588b79d5c5f8ff7fbab2273e67681'
 old=read(q.r2)
 assert not {x['document'] for x in old}&{t['doc_id'] for t in l.values()}
 ids=C.defaultdict(dict)
 for i,k in l.items():
  if h[i]:ids[k['block']][i]=(k,h[i])
 rr={}; a=read(q.corpus/'clean-manifest.json')['blocks']
 with cf.ProcessPoolExecutor(q.workers) as pool:
  for x in pool.map(readblock,((q.corpus,q.annotation,q.stage5,n,ids[n['block']]) for n in a if n['block'] in ids)):
   assert not set(x)&set(rr);rr.update(x)
 c=C.Counter(r['kind'] for r in rr.values());assert c=={'upos_only':21,'lemma_only':11,'both':9,'boundary':5},c
 ordered=[dict(r,id=f'E{i:03d}') for i,(_,r) in enumerate(sorted(rr.items()),1)]
 write(q.out/'RESIDUAL_PRIVATE.json',ordered)
 proof={'base_revision':'R2','diagnostic_opportunities_resolved':sum(r is not None for r in h.values()),'addressed_disagreements':len(ordered),'axes':c,'source_frozen_reference_sha256':base.strong(m/'reference-private.json'),'all_original_R2_patches_document_disjoint':True,'exact_cases_sha256':base.strong(q.out/'RESIDUAL_PRIVATE.json'),'no_acceptance_data_accessed':True}
 write(q.out/'DIAGNOSTIC_SOURCE_RECEIPT.json',proof);print(base.dump(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('review','r2','corpus','annotation','stage5','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--workers',type=int,default=5);main(p.parse_args())

"""Consume compiler-certified exact source positions, without raw texts."""
import hashlib,json
from pathlib import Path
GENRES={'discussion','encyclopedia','fiction','news','science_official'}
PARK={'FRMWT-WRITTEN-au':('le','Sing'),'FRMWT-WRITTEN-aux':('les','Plur')}
FIELDS=['doc_id','source_index','sentence_index','token_index','child_index','parent_start','parent_end','document_text_sha256','rule_id']
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(entry,root,config):
 p=root/entry['mwt_path']
 if sha(p)!=entry['mwt_sha256']:raise ValueError('MWT sidecar SHA drift')
 s=json.loads(p.read_bytes())
 for k,v in dict(version='FRMWT-written-r1',input_revision='V4',stage6_baseline_r3_lock_sha256=config['mwt_base_lock_sha256'],independent_chunk_receipt_sha256=entry['independent_chunk_receipt_sha256'],block=entry['index'],source_c03_sha256=config['mwt_source_c03'],guard_sha256=config['mwt_guard_sha256'],stage4_block_sha256=entry['sha256'],span_fallback_sha256=entry['fallback_sha256'],stage6_frozen_r1_lock_sha256=config['mwt_base_lock_sha256'],final_document_mask_sha256=config['mwt_docmask_sha256'],fields=FIELDS).items():
  if s[k]!=v:raise ValueError('MWT provenance field drift '+k)
 arr=s['receipts']; data={}
 if len(arr)!=s['counts']['additional_vs_frozen_R1_MWT_blockers'] or len(arr)!=entry['mwt_candidate_children']:raise ValueError('MWT receipt candidate count mismatch')
 previous=(-1,-1,-1,-1)
 for id_,oi,si,ti,wi,a,b,h,rule in arr:
  key=(id_,si,ti,wi);ordered=(oi,si,ti,wi)
  if key in data or ordered<=previous or wi not in (0,1) or rule not in PARK:raise ValueError('bad MWT pointer or rule')
  previous=ordered;data[key]=(oi,a,b,h,rule)
 return data
def precondition(receipt,source_index,genre,H,sent,ti):
 oi,a,b,h,rule=receipt
 x,y,ww=sent[ti]
 if (oi,a,b,h)!=(source_index,x,y,H) or genre not in GENRES or len(ww)!=2 or ti+1>=len(sent):raise ValueError('MWT source/context precondition wrong')
 child,num=PARK[rule]
 if len(rule.rsplit('-',1)[1])!=b-a or [tuple(w[:3]) for w in ww]!=[('à','à','ADP'),(child,'le','DET')]:raise ValueError('MWT existing children/preconditions drift')
 nx,ny,nw=sent[ti+1]
 if not (1<=nx-y<=3 and len(nw)==1 and nw[0][2]=='NOUN' and nw[0][0]==nw[0][0].lower() and tuple(nw[0][4:6])==(nx,ny) and 'Number='+num in (nw[0][3] or '').split('|')):raise ValueError('MWT attested next nominal drift')
 return rule

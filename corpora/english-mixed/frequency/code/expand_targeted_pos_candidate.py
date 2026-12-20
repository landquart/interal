#!/usr/bin/env python3
"""Compute an exact, dictionary-guarded candidate on locked independent developmental contexts only."""
import argparse,collections,json,time
from pathlib import Path
from types import SimpleNamespace
import stage1_build as base
from audit_stage5_final import Evidence, classification, key, NONREAL
from compare_fixed_token_pos import electra

CAP={'NOUN','ADJ','PROPN'};LEX={'NOUN','ADJ','VERB'};PROPN='PROPN'
def run(work,plan,models,weights,backbone,revision,lexicon):
 import stanza
 from stanza.models.common.doc import Document
 from stanza.pipeline.core import DownloadMethod
 t0=time.monotonic();lock=json.loads((work/'selection-lock.json').read_bytes());p=work/'positions-private.json'
 if base.strong(p)!=lock['bound_private_locator_sha256'] or base.strong(plan)!=lock['plan_sha256']:raise ValueError('frame definition drift')
 for n,h,c in lock['packets']:
    if base.strong(work/n)!=h or len(json.loads((work/n).read_bytes()))!=c:raise ValueError('review packet drift')
 f=json.loads(p.read_bytes());risk=sorted(k for k,r in f.items() if r['stratum']!='controls');rows=[f[k]['base_sentence'] for k in risk]
 print(base.dump({'stage':'starting_offline_electra','risk_sentences':len(rows),'skipped_unselected_controls':len(f)-len(rows)}),flush=True)
 tags,provenance=electra(rows,SimpleNamespace(models=models,electra_tagger=weights,backbone=backbone,backbone_revision=revision),full_tags=True)
 print(base.dump({'stage':'completed_offline_electra','seconds':round(time.monotonic()-t0,3),'risk_sentences':len(rows)}),flush=True)
 ev=Evidence(lexicon);opts={};gates=collections.Counter();cost=collections.Counter();review={};pool=[];changed=[]
 for cid,r in sorted(f.items()):
    s=r['base_sentence'];i=r['target_index'];old=s[i];klass=classification(old,ev)[2];gates['all_cases']+=1
    review[cid]={'stratum':r['stratum'],'genre':r['genre'],'base':[old[1],old[2]],'candidate':[old[1],old[2]],'base_status':klass,'candidate_status':klass,'action':'none','exact_source_span':old[6:8]}
    if r['stratum']=='controls':gates['excluded_control_without_inference']+=1
 for cid,preds in zip(risk,tags,strict=True):
    r=f[cid];i=r['target_index'];sent=r['base_sentence'];old=sent[i]; pos,xpos,feats=preds[i];n0=old[2];tagset={n0,pos};store=review[cid];cost['risk_words_sent_to_electra']+=len(sent)
    store['before_guard_proposed_upos']=pos
    if pos==n0:gates['agreed_no_patch']+=1;continue
    ok=(r['stratum']=='homograph' and tagset<=set(r['possible_lexical_pos'])<=LEX) or (r['stratum']=='medial_caps' and tagset<=CAP)
    if not ok:gates['refused_by_pair_gate']+=1;continue
    if pos in NONREAL or n0 in NONREAL:raise ValueError('denominator shifted')
    opts[cid]=(pos,xpos,feats);changed.append(cid)
    pool.append([{'id':k+1,'text':s[0],'upos':pos if k==i else s[2],'xpos':xpos if k==i else s[3],'feats':feats if k==i else s[4]} for k,s in enumerate(sent)])
 cost['sentences_relemmatized']=len(pool);start=time.monotonic()
 if pool:
    nlp=stanza.Pipeline('en',dir=str(models/'stanza'),package=None,processors={'lemma':'combined_nocharlm'},lemma_pretagged=True,use_gpu=False,download_method=DownloadMethod.NONE,verbose=False)
    d=nlp(Document(pool));assert len(d.sentences)==len(pool)
    for cid,s0 in zip(changed,d.sentences,strict=True):
       r=f[cid];i=r['target_index'];original=r['base_sentence'];old=original[i];pos,xpos,feats=opts[cid];w=s0.words[i];rr=review[cid]
       assert [j.text for j in s0.words]==[t[0] for t in original] and w.upos==pos and w.text==old[0]
       lemma=w.lemma or '_';new=[old[0],lemma,pos,xpos,feats,*old[5:]];status=classification(new,ev)[2]
       if (pos==PROPN and key(lemma)!=key(old[0])) or (pos!=PROPN and status!='observed_dictionary_head'):
          gates['refused_by_lexicon_or_shape']+=1;continue
       assert new[5:]==old[5:] and old[2] not in NONREAL and pos not in NONREAL
       gates['exact_candidate_patches']+=1
       rr.update(candidate=[lemma,pos],candidate_status=status,action='candidate_guarded_exact',expected_old_token=old,replacement_token=new)
 elapsed=time.monotonic()-t0
 z={'receipt':{'candidate_predictions_locked_without_review_answers':True,'selection_sha256':base.strong(work/'selection-lock.json'),
     'plan_sha256':base.strong(plan),'lexicon_sha256':base.strong(lexicon),'stanza_lemma_model_sha256':base.strong(models/'stanza/en/lemma/combined_nocharlm.pt'),
     'provenance':provenance,'gate_totals':dict(gates),'cost_totals':dict(cost),'relemmatize_after_pos_seconds':round(time.monotonic()-start,3),
     'wall_seconds':round(elapsed,3),'data_still_private':True,'corpus_denominator_and_token_positions_unchanged_in_shadow':True},'cases':review}
 base.put_json(work/'candidate-private.json',z);print(base.dump(z['receipt']),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('work','plan','models','weights','backbone','lexicon'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--revision',required=True);x=p.parse_args();run(x.work,x.plan,x.models,x.weights,x.backbone,x.revision,x.lexicon)

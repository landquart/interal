#!/usr/bin/env python3
"""Recreate exactly the old model-review discrepancies as private addressable cases."""
import argparse,collections,heapq,json,os
from pathlib import Path
import stage1_build as base
import english_context_patches as en
from verify_stage7 import parser,pair_str

def run(corpus,ann,st5,oldblind,oldstage7,extension,out):
 manifest_path=corpus/'clean-manifest.json';mm=json.loads(manifest_path.read_bytes());a={x['block']:x for x in mm['blocks']};idx=json.loads((oldblind/'positions-private.json').read_bytes());r=json.loads((oldblind/'selection-lock.json').read_bytes());mech=json.loads((oldstage7/'mechanical-and-blind.json').read_bytes());m=json.loads((oldstage7/'blind-predictions-private.json').read_bytes());assert len(idx)==800 and r['positions_signature']==base.strong(oldblind/'positions-private.json') and r['source_manifest_sha256']==base.strong(manifest_path)
 typed=collections.Counter(); by_doc=collections.defaultdict(list); outcases={};gfiles={x['file']:x['sha256'] for x in mech['linguistic_holdout']['reviewer_packets']};b0=collections.Counter()
 for fil in sorted(oldblind.glob('holdout-*-gold*.json')):
    assert base.strong(fil)==gfiles[fil.name]
    for row in json.loads(fil.read_bytes()):
      c=row['case'];j=idx[c]; assert c in m;q={(t['a'],t['b']):t for t in m[c]};at=j['context_start'];bk=j['block'];d=j['doc_id']
      for k,v in enumerate(row['annotations'],1):
        start,end=v['a']+at,v['b']+at;t=q.get((start,end)); gold=(v['lemma'],v['upos']);pred=None if t is None else t['corrected']; al=v.get('alt',[])
        le=t is None or pair_str(gold)[0]!=pair_str(pred)[0];po=t is None or gold[1]!=pred[1]
        if not le and not po:continue
        tp='boundary' if t is None else 'both' if le and po else 'lemma' if le else 'upos';b0[tp]+=1
        case={'cohort':'original_800_diagnostic_now','old_case':c,'original_rank_within_case':k,'initial_error_axis':tp,'absolute_target':[start,end], 'original_reference':gold,'reference_alternatives':al,'released_predicted':pred,'old_context_start':at,'from_model_reference':True,'doc_id':d,'clean_sha':j['raw_text_sha256'],'block':bk,'match_was_tolerated_by_reference':pred is not None and pair_str(pred) in [pair_str(x) for x in al]}
        typed[tp]+=1; by_doc[bk,d].append(case)
 assert dict(typed)=={'upos':38,'lemma':13,'both':5,'boundary':6},typed
 S=json.loads((extension/'selection-lock.json').read_bytes()); oldpos=json.loads((extension/'positions-private.json').read_bytes()); pc=json.loads((extension/'candidate-private.json').read_bytes());
 add={}
 for n,h,c in S['packets']:
    p=extension/n; q=extension/(p.stem+'-review.json');assert base.strong(p)==h
    for y in json.loads(q.read_bytes()):
       if y['case'] in add:raise ValueError('duplicate extended label')
       add[y['case']]=y
 ep={}
 for c,y in sorted(pc['cases'].items()):
    nd=y.get('before_guard_proposed_upos');base0=y['base']
    if nd is None or nd==base0[1]:continue
    z=oldpos[c];ref=add[c];rr=z['base_sentence'][z['target_index']];assert tuple(rr[6:8])==tuple(y['exact_source_span']);ep[c]={'clean_ref':None,'cohort':'expanded_270_diagnostic','old_case':c,'original_rank_within_case':1,'initial_error_axis':'extended_variant','absolute_target':rr[6:8],'original_reference':[ref.get('lemma'),ref.get('upos')],'reference_alternatives':ref['alternatives'],'released_predicted':base0,'electra_predicted':y['candidate'],'electra_raw_tag':nd,'electra_action':y['action'],'doc_id':z['doc_id'],'from_model_reference':True}
 assert len(ep)==8
 need_ids={k[1] for k in by_doc}; used=set(need_ids)|{x['doc_id'] for x in ep.values()};assert len(used)==len(need_ids)+len(ep)
 source_by_id={d:x for (_,d),uu in by_doc.items() for x in [uu[0]['block']]}; byext={x['doc_id']:x for x in ep.values()};
 for b in mm['blocks']:
    i=b['block']; j=list(u for (k,d),g in by_doc.items() if k==i for u in g)
    if not j and not byext:continue
    found={}
    for d in base.zlines(corpus/b['filename']):
      ii=d['id']
      if ii in source_by_id and source_by_id[ii]==i:found[ii]=d
      if ii in byext:
         e=byext.pop(ii);e['block']=i;e['clean_sha']=d['sha256'];by_doc[i,ii].append(e);found[ii]=d
    if not found:continue
    spec=json.loads((st5/f'st5-{i:04d}.json').read_bytes());p=ann/f'annotations-{i:04d}.jsonl.zst';q=st5/spec['patch']['filename']; assert base.strong(p)==spec['stage4_sha256'] and base.strong(q)==spec['patch']['sha256'] and base.strong(corpus/b['filename'])==b['sha256']
    patches=parser(q); got=set()
    for d in base.zlines(p):
       did=d['id'];f=found.get(did)
       if f is None:continue
       assert d['sha256']==f['sha256'];got.add(did); sents=[en.apply_exact_patches(ss,patches.get((did,j),[]),doc_id=did,sentence_id=j) for j,ss in enumerate(d['sentences'],1)];t=f['text']
       for case in by_doc[i,did]:
          assert case['clean_sha']==f['sha256'];aa,zz=case['absolute_target'];matches=[];sent_notes=[]
          for j,ss in enumerate(sents,1):
             if not ss or aa>=ss[-1][7] or zz<=ss[0][6]:continue
             if any(x[6]<zz and x[7]>aa for x in ss):
                sent_notes.append([j,ss[0][6],ss[-1][7]])
             for l,x in enumerate(ss,1):
               if x[6]<zz and x[7]>aa:matches.append({'sentence':j,'token':l,'tuple':x,'exact_span':x[6:8]==[aa,zz]})
          cl=max(0,aa-220);cr=min(len(t),zz+220)
          while cl>0 and t[cl-1].isalnum():cl-=1
          while cr<len(t) and t[cr].isalnum():cr+=1
          if case['released_predicted'] is not None:
             assert sum(1 for x in matches if x['exact_span'] and x['tuple'][1:3]==case['released_predicted'])==1,(case['old_case'],matches)
          case.update({'private_exact_matches':matches,'private_overlapping_sentence_spans':sent_notes,'private_surface':t[aa:zz],'private_context':t[cl:cr],'context_start':cl,'private_context_target':[aa-cl,zz-cl], 'source':f['source'],'genre':f['genre'],'license':f['license'],'canonical_annotation_block_sha':spec['stage4_sha256'],'existing_context_patch_block_sha':spec['patch']['sha256']})
          outcases[(case['cohort'],case['old_case'],case['original_rank_within_case'])]=case
    assert got==set(found)
 assert not byext and len(outcases)==70
 results=[];jj=collections.Counter()
 for k,v in sorted(outcases.items(),key=lambda z:(z[0][0]!='original_800_diagnostic_now',z[0][1],z[0][2])):
     prefix='D' if v['cohort']=='original_800_diagnostic_now' else 'X';jj[prefix]+=1;v['audit_id']=prefix+'%03d'%jj[prefix];results.append(v)
 private=out/'locked-addressable-cases-private.json';base.put_json(private,results)
 receipt={'base_report_sha256':base.strong(oldstage7/'mechanical-and-blind.json'),'source_corpus_sha256':base.strong(manifest_path),'private_case_set_sha256':base.strong(private),'original_strict_disagreements':dict(typed),'expanded_initial_model_disagreements':len(ep),
          'all_addresses_reconstructed_from_actual_unchanged_source_and_stage5_tokens':True,'case_count':len(results),'unique_original_documents':len(need_ids),'old_reference_is_model_only':True,'adjudication_conflicted_these_are_no_longer_heldout':True}
 base.put_json(out/'locked-audit-receipt.json',receipt);print(base.dump(receipt),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('corpus','ann','st5','oldblind','oldstage7','extension','out'):p.add_argument('--'+n,type=Path,required=True)
 q=p.parse_args();run(q.corpus,q.ann,q.st5,q.oldblind,q.oldstage7,q.extension,q.out)

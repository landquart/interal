#!/usr/bin/env python3
"""Apply manually approved exact-address token corrections, and verify via block replay.
No inference or similar-word expansions. The case and address inputs must stay private.
"""
from __future__ import annotations
import argparse,collections,copy,hashlib,os,json,time
from pathlib import Path
import zstandard as zstd
import stage1_build as base
import english_context_patches as en
from verify_stage7 import parser
from audit_stage5_final import Evidence, classification, folded, NONREAL

SCHEME='interal-en-mixed-R2-addressed-only-v1'
OUTCOMES={'alternative','real_error','reference_error','unresolved','experimental_regression'}

def cases(work,locked,decisions,ev):
 c=json.loads(locked.read_bytes());by={r['audit_id']:r for r in c};d={};signed=[];public=[];stats=collections.Counter();axis=collections.Counter()
 for line in decisions.read_text().splitlines():
    n,kind,confidence,evidence,l,p,x,m,note=line.split('\t',8);assert n in by and n not in d and kind in OUTCOMES and confidence in ('high','medium') and len(note)>25
    q=by[n]; patch=None; aa,zz=q['absolute_target']; ref=q['original_reference']; model=q['released_predicted']; group=n[0];stats[group,kind]+=1;axis[group,q['initial_error_axis']]+=1
    if kind=='real_error':
        assert confidence=='high' and l!='-' and p!='-'
        if n=='D038':
            can=q['private_exact_matches'];assert len(can)==2 and len({u['sentence'] for u in can})==1
            assert can[0]['tuple'][6]==aa and can[0]['tuple'][7]==can[1]['tuple'][6] and can[1]['tuple'][2]=='PUNCT' and can[1]['tuple'][7]==zz
            v=can[0];scope='contained_lexical_token_corrected_full_gold_span_still_differs'
        else:
            cand=[u for u in q['private_exact_matches'] if u['exact_span'] and u['tuple'][1:3]==model];assert len(cand)==1,n
            v=cand[0];scope='target_exact_span'
        old=v['tuple'];new=[old[0],l,p,x,m,*old[5:]];assert (old[2] in NONREAL)==(p in NONREAL) and old[5:]==new[5:] and old[0]==new[0] and old[1:3]!=new[1:3]
        cb=classification(old,ev);ca=classification(new,ev)
        patch={'id':n,'block':q['block'],'document':q['doc_id'],'clean_document_sha256':q['clean_sha'],'source':q['source'],'genre':q['genre'],
              'canonical_annotation_block_sha':q['canonical_annotation_block_sha'],'baseline_patch_block_sha':q['existing_context_patch_block_sha'],
              'ordinal_sentence':v['sentence'],'ordinal_token':v['token'],'start':old[6],'end':old[7],'expected_old_token':old,'revised_token':new,'scope':scope,
              'old_counter_key':cb,'new_counter_key':ca,'cohort':q['cohort']}
        signed.append(patch)
    else:assert [l,p,x,m]==['-']*4
    d[n]=dict(q,decision=kind,confidence=confidence,criteria_sources=evidence.split(','),case_specific_analysis_ru=note,applied_patch=patch)
    public.append({'opaque_audit_id':n,'cohort':q['cohort'],'difference_kind':q['initial_error_axis'],'decision':kind,'confidence':confidence, 'sources':evidence.split(','),
         'base_UPOS':None if model is None else model[1],'model_reference_UPOS':ref[1], 'released_candidate_changed':patch is not None, 'revised_UPOS':patch['new_counter_key'][1] if patch else None,'scope':patch['scope'] if patch else None,'reason_ru':note})
 assert set(d)==set(by) and len(d)==70 and len(signed)==26
 pos=[(u['block'],u['document'],u['ordinal_sentence'],u['ordinal_token']) for u in signed];assert len(set(pos))==len(pos)
 plans='locked-occurrence-patches-private.json';df='full-adjudication-private.json';rc='private-compiled-revision-receipt.json'
 base.put_json(work/df,d);base.put_json(work/plans,signed)
 s={'scheme':SCHEME,'adjudicator':'Astra diagnostic model reviewer; no human certification','owner_document_addresses_not_released':True,'exact_occurrence_patches_planned':len(signed),'adjudication_inputs_locked_sha256':base.strong(locked),
    'private_patch_plan_locked_sha256':base.strong(work/plans),'private_case_detail_sha256':base.strong(work/df),'private_manual_decisions_sha256':base.strong(decisions),
    'outcomes_by_cohort':{g:{t:n for (o,t),n in sorted(stats.items()) if o==g} for g in ('D','X')}, 'original_disagreement_axes':{t:n for (g,t),n in sorted(axis.items()) if g=='D'},
    'category_explanations':{'D':'62 previously unsighted then opened, now diagnostic only','X':'8 expanded probe disagreements, diagnostic only'},
    'cases_per_opaque_number_without_source_address':public}
 base.put_json(work/'case-audit-public.json',s);base.put_json(work/rc,{'frozen_private_patch_plan_sha256':base.strong(work/plans),'shadow_source_safely_bound':True});return signed,s

def asmap(c):return {i:v for i,v in c.items() if v}
def read_counts(p):
 c=collections.Counter()
 for v in base.zlines(p):
    assert tuple(v[:-1]) not in c and v[-1]>0
    c[tuple(v[:-1])]=v[-1]
 return c

def replay_changed_block(i,planned,basecounts,baseline_st5,corpus,blk,ann,ev):
 receipt=json.loads((baseline_st5/f'st5-{i:04d}.json').read_bytes());p=ann/f'annotations-{i:04d}.jsonl.zst';s=corpus/blk['filename'];oldpatch=baseline_st5/receipt['patch']['filename'];counts=basecounts/receipt['counts']['filename']
 assert base.strong(p)==receipt['stage4_sha256'] and base.strong(oldpatch)==receipt['patch']['sha256'] and base.strong(s)==blk['sha256'] and base.strong(counts)==receipt['counts']['sha256']
 all0={};group=collections.defaultdict(dict); ids=hashlib.sha256();old=collections.Counter(); new=collections.Counter();d=collections.Counter();symbols=collections.Counter();status_transitions=collections.Counter();found=set(); reversals=0; declarations=[]
 for pat in planned:
    assert pat['block']==i and pat['canonical_annotation_block_sha']==receipt['stage4_sha256'] and pat['baseline_patch_block_sha']==receipt['patch']['sha256']
    a=(pat['document'],pat['ordinal_sentence'],pat['ordinal_token']);group[(a[0],a[1])][a[2]]=pat
 assert sum(map(len,group.values()))==len(planned)
 basepatch=parser(oldpatch)
 for ad,clean in zip(base.zlines(p),base.zlines(s),strict=True):
    k=ad['id'];assert k==clean['id'] and ad['sha256']==clean['sha256'] and ad['source']==clean['source'] and ad['genre']==clean['genre'];src,g=ad['source'],ad['genre'];f=folded(k);ids.update(k.encode()+b'\n');symbols['documents']+=1
    for j,u in enumerate(ad['sentences'],1):
       uu=en.apply_exact_patches(u,basepatch.pop((k,j),[]),doc_id=k,sentence_id=j);items=group.pop((k,j),{}); ss=list(uu);pr=[]
       for t,pat in items.items():
          assert len(uu)>=t>0 and pat['clean_document_sha256']==ad['sha256'] and src==pat['source'] and g==pat['genre'] and pat['id'] not in found
          got=uu[t-1];repl=pat['revised_token'];assert got==pat['expected_old_token'] and got[5:]==repl[5:] and got[0]==repl[0] and got[2] not in NONREAL and repl[2] not in NONREAL
          assert clean['text'][got[6]:got[7]]==got[0] and got[1:3]!=repl[1:3]
          p0=classification(got,ev);p1=classification(repl,ev);assert p0==tuple(pat['old_counter_key']) and p1==tuple(pat['new_counter_key'])
          declarations.append({'audit_id':pat['id'],'genre':g,'source':src,'previous':[src,g,f,*p0], 'revised':[src,g,f,*p1]});status_transitions[(p0[-1],p1[-1])]+=1
          ss[t-1]=repl;pr.append((t-1,got));found.add(pat['id'])
       for x,y in zip(uu,ss,strict=True):
          assert x[0]==y[0] and x[5:]==y[5:] and (x[2] in NONREAL)==(y[2] in NONREAL)
          before=classification(x,ev);after=classification(y,ev) if x!=y else before
          old[(src,g,f,*before)]+=1;new[(src,g,f,*after)]+=1
          symbols['tokens']+=1;symbols['denominator']+=int(x[2] not in NONREAL);d[(src,g,f)]+=int(x[2] not in NONREAL)
       for t,was in pr:ss[t]=was;reversals+=1
       assert ss==uu
 assert ids.hexdigest()==receipt['id_sequence_sha256'] and {x[0]:symbols[x[0]] for x in [('documents',),('tokens',),('denominator',)]}=={k:receipt['post_totals'][k] for k in ('documents','tokens','denominator')}
 assert {x[:-1]:x[-1] for x in map(tuple,receipt['denominator_by_source_genre_fold'])}==dict(d)
 assert read_counts(counts)==old and not basepatch and not group and found=={x['id'] for x in planned} and reversals==len(planned)
 # Independently apply the 2-sided occurrence delta to the prior persisted counters.
 delta=collections.Counter();
 for x in declarations:delta[tuple(x['previous'])]-=1;delta[tuple(x['revised'])]+=1
 rem=read_counts(counts);rem.update(delta)
 if any(q<0 for q in rem.values()) or asmap(rem)!=dict(new):raise ValueError('full affected-block independent replay mismatch')
 return receipt,new,delta,dict(status_transitions),dict(symbols),declarations

def build(work,corpus,ann,base5,basecounts,lexicon,expected_receipt):
 root=work/'application';root.mkdir(exist_ok=True,parents=True);out5=root/'stage5';cout=root/'counts';out5.mkdir(exist_ok=True);cout.mkdir(exist_ok=True); cert=root/'application-proof.json'
 if cert.exists():raise ValueError('use a new revision output or verify old receipt')
 ev=Evidence(lexicon);plans,au=cases(work,work/'locked-addressable-cases-private.json',work/'adjudication-decisions-private.tsv',ev);p=work/'locked-occurrence-patches-private.json'; manifest=base5/'stage5-manifest.json'; c=copy.deepcopy(json.loads(manifest.read_bytes()));assert c['inputs']['lexicon_sha256']==base.strong(lexicon)
 ss={v['block']:v for v in json.loads((corpus/'clean-manifest.json').read_bytes())['blocks']};sig=r_sha=base.HASH(base.dump({'scheme':SCHEME,'input_stage5_sha256':base.strong(manifest),'address_patch_sha256':base.strong(p),'mechanism_sha256':base.strong(Path(__file__))}).encode());c['signature']=sig
 c['inputs']=dict(c['inputs'],historical_declared_stage5_signature=json.loads(manifest.read_bytes())['signature'],addressed_revision_signature=r_sha,expected_old_policy='exact document, checksum, character offsets, sentence and token position; only address list; correction scope independent of human acceptance')
 c['addressed_revision_only']=True;c['addressed_patch_count']=len(plans);c['private_position_plan_sha256']=base.strong(p)
 assigned=collections.defaultdict(list);t=collections.Counter(); transitions=collections.Counter();all_decl=[];proof={}; changes=0;start=time.monotonic()
 for v in plans:assigned[v['block']].append(v)
 for i in sorted(ss):
    bi=ss[i];q=json.loads((base5/f'st5-{i:04d}.json').read_bytes()); pp=base5/q['patch']['filename'];destpatch=out5/pp.name;c0=basecounts/q['counts']['filename'];d=cout/c0.name
    assert c['blocks_sha256'][str(i)]=={'annotation':q['stage4_sha256'],'patch':q['patch']['sha256'],'counts':q['counts']['sha256']}
    q['inputs_signature']=sig;os.link(pp,destpatch)
    if i in assigned:
       result,new,delta,t0,balance,declarations=replay_changed_block(i,assigned[i],basecounts,base5,corpus,bi,ann,ev);all_decl.extend(declarations);transitions.update(t0);t.update(balance)
       z=zstd.ZstdCompressor(level=7,write_checksum=True)
       with zstd.open(d.with_suffix('.part'),'wb',cctx=z) as w:
           for k,count in sorted(new.items()):w.write(base.dump([*k,count]).encode()+b'\n')
       d.with_suffix('.part').replace(d)
       before=collections.Counter(q['post_totals']);after=collections.Counter(balance)
       for k,x in new.items():after[k[-1]]+=x
       for name in ('tokens','documents','denominator'):assert before[name]==after[name]
       q['post_totals']=dict(after);q['num_counter_rows']=len(new);h=base.strong(d)
       c['blocks_sha256'][str(i)]['counts']=h;q['counts']['sha256']=h;q['addressed_revision_patches']=len(assigned[i]);changes+=int(h!=result['counts']['sha256'])
       u=collections.Counter(c['totals']);u.subtract(before);u.update(after);c['totals']=dict(u)
       proof[str(i)]={'before_counter_sha256':result['counts']['sha256'],'after_counter_sha256':h,'fixed_positions':len(assigned[i]),'fully_replayed_documents':balance['documents'],'fully_replayed_denominator':balance['denominator'],'full_baseline_replay_and_independent_delta_agree':True}
       print(base.dump({'verified_affected_blocks':len(proof),'total_affected_blocks':len(assigned),'fixed_positions':len(assigned[i]),'block':i}),flush=True)
    else:
       # Unchanged count and patch inputs are hard links. Stage 6 verifies their actual bytes again.
       os.link(c0,d)
    base.put_json(out5/f'st5-{i:04d}.json',q)
 assert sum(v['fixed_positions'] for v in proof.values())==26 and all(c['totals'][n]==json.loads(manifest.read_bytes())['totals'][n] for n in ('tokens','documents','denominator'))
 assert c['totals']['denominator']==50_335_500
 base.put_json(out5/'stage5-manifest.json',c);base.put_json(root/'addresses-to-count-deltas-private.json',all_decl)
 rpt={'scheme':SCHEME,'previous_reduction_receipt_sha256':base.strong(expected_receipt),'previous_stage5_sha256':base.strong(manifest),'revision_stage5_sha256':base.strong(out5/'stage5-manifest.json'),'checked_compiled_patch_plan_sha256':base.strong(p),
      'all26_exact_addresses_applied_and_roundtripped':True,'no_new_token_or_document_id':True,'token_count_and_full_denominator_unchanged':True,'no_other_raw_token_changed':True,
      'changed_count_blocks':changes,'exact_affected_blocks_independently_replayed':len(assigned),'copied_unchanged_blocks':len(ss)-len(assigned),'partially_corrected_boundary_case_offsets_retained':1,'replayed_accepted_document_totals':dict(t),
      'old_document_count':c['totals']['documents'],'old_and_new_full_denominator':c['totals']['denominator'],'old_and_new_full_token_count':c['totals']['tokens'],'full_baseline_stage5_rules_and_old_hashes_preserved':True,
      'disposition_transitions':[[a,b,v] for (a,b),v in sorted(transitions.items())],'affected_block_checkpoints':proof,'elapsed_seconds':round(time.monotonic()-start,3)}
 base.put_json(cert,rpt);print(base.dump({k:v for k,v in rpt.items() if k!='affected_block_checkpoints'}),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for z in ('work','corpus','ann','base5','basecounts','lexicon','expected-receipt'):p.add_argument('--'+z,type=Path,required=True)
 a=p.parse_args();build(a.work,a.corpus,a.ann,a.base5,a.basecounts,a.lexicon,a.expected_receipt)

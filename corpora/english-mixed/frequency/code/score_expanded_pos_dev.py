#!/usr/bin/env python3
"""Score the fixed development screen; emit safe aggregates and no corpus excerpts or lexical positions."""
import argparse,collections,json
from pathlib import Path
import stage1_build as base
from audit_stage5_final import key, NONREAL
from compare_fixed_token_pos import probability
UPOS={'ADJ','ADP','ADV','AUX','CCONJ','DET','INTJ','NOUN','NUM','PART','PRON','PROPN','PUNCT','SCONJ','SYM','VERB','X'}
def run(work,plan,out):
 cfg=json.loads(plan.read_bytes());target=cfg['criterion'];lock=json.loads((work/'selection-lock.json').read_bytes());sel=work/'selection-lock.json';infer=work/'candidate-private.json';z=json.loads(infer.read_bytes());r=z['receipt'];cases=z['cases']
 if r['selection_sha256']!=base.strong(sel) or r['plan_sha256']!=base.strong(plan) or lock['plan_sha256']!=r['plan_sha256']:raise ValueError('plan/selection candidate drift')
 labels={};returns=[];C=collections.defaultdict(collections.Counter);modes=collections.Counter();disposition_delta=collections.Counter()
 for n,sha,size in lock['packets']:
    p=work/n;gold=p.with_name(p.stem+'-review.json');a=json.loads(p.read_bytes());q=json.loads(gold.read_bytes());bounds={x['case'] for x in a}
    if base.strong(p)!=sha or len(q)!=size or len(bounds)!=size or {x['case'] for x in q}!=bounds or set(labels)&bounds:raise ValueError('missing or duplicated model grades')
    returns.append({'reviewed_cases':len(q),'file_sha256':base.strong(gold),'reference_kind':'independent blind model judgments'})
    labels.update({x['case']:x for x in q})
 if set(labels)!=set(cases) or len(labels)!=cfg['independent_documents']:raise ValueError('label/candidate join drift')
 for n,v in cases.items():
    a=labels[n];b=v['base'];p=v['candidate'];g=v['genre'];l=v['stratum'];new=v['action']=='candidate_guarded_exact';scopes=['all','stratum:'+l,'genre:'+g,'risk_or_control:'+('risk' if l!='controls' else 'control')]
    if new:
       assert v['expected_old_token'][5:]==v['replacement_token'][5:] and len(v['exact_source_span'])==2 and b[1] not in NONREAL and p[1] not in NONREAL and l!='controls'
       disposition_delta[(v['base_status'],v['candidate_status'])]+=1
    for k in scopes:
       c=C[k];c['contexts']+=1;c['changed']+=int(new);c['lemma_changed']+=int(key(b[0])!=key(p[0]));c['upos_changed']+=int(b[1]!=p[1]);c['abstained']+=int(bool(a.get('abstain')))
    if a.get('abstain'):continue
    w=a['lemma'],a['upos']
    if w[1] not in UPOS or not isinstance(w[0],str) or not w[0].strip():raise ValueError('invalid independent labels')
    t=(key(w[0]),w[1]);before=key(b[0]),b[1];after=key(p[0]),p[1];al={(key(x[0]),x[1]) for x in a.get('alternatives',())}
    for k in scopes:
     c=C[k];c['scored']+=1;c['base_lemma']+=int(before[0]==t[0]);c['candidate_lemma']+=int(after[0]==t[0]);c['base_UPOS']+=int(before[1]==t[1]);c['candidate_UPOS']+=int(after[1]==t[1]);c['base_joint']+=int(before==t);c['candidate_joint']+=int(after==t)
     c['base_joint_with_alternates']+=int(before==t or before in al);c['candidate_joint_with_alternates']+=int(after==t or after in al)
     c['lemma_gains']+=int(before[0]!=t[0] and after[0]==t[0]);c['lemma_regressions']+=int(before[0]==t[0] and after[0]!=t[0]);c['UPOS_gains']+=int(before[1]!=t[1] and after[1]==t[1]);c['UPOS_regressions']+=int(before[1]==t[1] and after[1]!=t[1])
    if new:modes['changed_agrees_strict_both']+=int(after==t);modes['changed_scored']+=1
 c=C['all'];rr=C['risk_or_control:risk'];cc=C['risk_or_control:control'];pval=probability(rr['UPOS_gains'],rr['UPOS_regressions']);rules={'min_comparable_total':c['scored']>=target['minimum_comparable_total'],'min_comparable_risk':rr['scored']>=target['minimum_comparable_risk'], 'net_UPOS':rr['UPOS_gains']-rr['UPOS_regressions']>=target['minimum_exact_upos_net_gain_risks'],
 'UPOS_regressions':rr['UPOS_regressions']<=target['max_exact_upos_regressions_risks'],'paired_UPOS':pval<=target['max_exact_p_two_sided'],'net_lemma':c['lemma_gains']-c['lemma_regressions']>=target['minimum_exact_lemma_net_gain_all'],'lemma_regressions':c['lemma_regressions']<=target['max_lemma_regressions'],'unchanged_controls':cc['changed']<=target['maximum_changed_controls']}
 q={'all_private_case_ids_exactly_reconciled':True,'previous_800_not_used':True,'human_validation':False,'candidate_gate_status':'further_independent_review_only' if all(rules.values()) else 'not_fit_for_corpus_application',
    'criteria_fixed_sha256':base.strong(plan),'selection_receipt_sha256':base.strong(sel),'candidate_receipt_sha256':base.strong(infer),'screen_requirements':rules,'fixed_numeric_pass_thresholds':target,
    'strict_risk_UPOS_exact_paired_two_sided':round(pval,6),'scored_by_blind_models':returns,'counts_by_blind_stratum':dict(C),'guarded_disposition_transitions':[[a,b,v] for (a,b),v in sorted(disposition_delta.items())],
    'changed_position_totals':dict(modes),'candidate_provenance':r,'no_full_corpus_run_or_release_change':True,'frequency_denominator_and_token_positions_unchanged_in_shadow':r['corpus_denominator_and_token_positions_unchanged_in_shadow'],
    'note':'Genre-stratified risk stress test, not a population-wide accuracy estimate. No new rule fitted after review. Development disagreements do not certify index use.'}
 base.put_json(out,q);print(base.dump({k:v for k,v in q.items() if k not in ('candidate_provenance','counts_by_blind_stratum','scored_by_blind_models')}));print(base.dump({k:v for k,v in C.items() if not k.startswith('genre:')}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('plan',type=Path);p.add_argument('out',type=Path);x=p.parse_args();run(x.work,x.plan,x.out)

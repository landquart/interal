#!/usr/bin/env python3
"""Summarize frozen gold disagreement without exposing text/lexemes or selecting any new rules."""
import argparse,collections,json,math
from pathlib import Path
import stage1_build as base
from audit_stage5_final import key
from verify_stage7 import wilson

Z=1.959963984540054

def need(n,p):
 def ok(j):
  q=j/n; b=Z*Z/n;return (q+b/2-Z*math.sqrt((q*(1-q)+b/4)/n))/(1+b)>=p
 l,r=0,n+1
 while l<r:
  m=(l+r)//2
  if ok(m):r=m
  else:l=m+1
 return l

def pass_probability(n, actual_accuracy, target):
 wins=need(n,target);fail_max=n-wins
 if fail_max<0:return 0.0
 q=1-actual_accuracy
 p=actual_accuracy**n;s=p
 for k in range(1,fail_max+1):
  p=p*(n-k+1)*q/(k*actual_accuracy);s+=p
 return s

def run(folder,stage7,dev_candidate,old_dev,out):
 pos=json.loads((folder/'positions-private.json').read_bytes());found=json.loads((stage7/'blind-predictions-private.json').read_bytes());mechanical=json.loads((stage7/'mechanical-and-blind.json').read_bytes());scores=mechanical['linguistic_holdout']['scores'];gates=scores['corrected:corpus'];
 E=collections.Counter();pos_changes=collections.Counter();genres=collections.defaultdict(collections.Counter);modes=collections.Counter()
 for f in sorted(folder.glob('holdout-*-gold*.json')):
    for r in json.loads(f.read_bytes()):
      i=r['case'];u=pos[i];k=u['context_start'];marks={(x['a'],x['b']):x for x in found[i]};g=genres[u['genre']]
      for p in r['annotations']:
        v=marks.get((p['a']+k,p['b']+k));want=(key(p['lemma']),p['upos']);g['scored']+=1
        if v is None:
           E['alignment_miss_both_metrics']+=1;g['exact_boundary_misses']+=1;g['lemma_misses']+=1;g['upos_misses']+=1;continue
        l,t=v['corrected'];got=key(l),t
        le=got[0]!=want[0];po=got[1]!=want[1];modes['base_and_corrected_values_differ']+=int(v['corrected']!=v['base']);g['lemma_misses']+=int(le);g['upos_misses']+=int(po)
        status='both_lemma_and_pos' if le and po else 'lemma_only' if le else 'upos_only' if po else 'no_strict_disagreement';E[status]+=1
        if po:pos_changes[(want[1],got[1])]+=1
        if status!='no_strict_disagreement' and got in {(key(x[0]),x[1]) for x in p.get('alt',[])}:modes['strict_joint_miss_accepted_by_review_convention']+=1
 total=sum(E.values());assert total==gates['joint']['total'] and E['no_strict_disagreement']==gates['joint']['agree']
 assert E['alignment_miss_both_metrics']+E['lemma_only']+E['both_lemma_and_pos']==total-gates['lemma']['agree']
 assert E['alignment_miss_both_metrics']+E['upos_only']+E['both_lemma_and_pos']==total-gates['upos']['agree']
 assert modes['strict_joint_miss_accepted_by_review_convention']==gates['joint_with_permitted_conventions']['agree']-gates['joint']['agree']
 candidates=json.loads(dev_candidate.read_bytes());p0=json.loads(old_dev.read_bytes()); by=candidates['conditional_metrics']; drows={}
 for name,a in [('lemma',0.99),('upos',0.98)]:
   given=gates[name]['agree'];min_sample=need(total,a);point=math.ceil(total*a)
   drows[name]={'point_estimate_percent':gates[name]['percent'],'observed_agreements':given,'scored_positions':total,'target_lower_95_wilson_proportion':a,'exact_agreements_needed_for_point_target_on_same_size':point,'exact_agreements_needed_for_lower_bound_on_same_size':min_sample, 'point_agreement_gap_not_target_for_retuning':point-given,'confidence_agreement_gap_not_target_for_retuning':min_sample-given}
 scenarios={str(n):{'max_lemma_errors_allowed':n-need(n,.99),'max_upos_errors_allowed':n-need(n,.98),'per_metric_pass_probability_if_true_995_and_988':[round(pass_probability(n,.995,.99),4),round(pass_probability(n,.988,.98),4)]} for n in (1500,2500,3000,4000,5000)}
 report={'strict_error_axes':dict(E),'count_only_mass_diagnostics':dict(modes),'raw_pos_confusions_not_causal_claims':[[a,b,c] for (a,b),c in pos_changes.most_common()],
         'genre_summary':dict(genres),'same_size_numeric_gap':drows,'development_only':{'fast_and_rule_variants':{k:v for k,v in by.items() if k.endswith(':ALL')},
           'additional_existing_no_tuning':candidates['additional_rules_checked'],'candidate_proposal_counts':candidates['triggers_diagnostic_only'],
           'fast_charlm_in_domain_joint':p0['paired']['stanza-char']['ALL'],'fast_charlm_independent_stress_lemma':[p0['test_reports'][k]['stats']['ALL']['lemma'] for k in ('stanza-fast','stanza-char')],
           'targeted_homograph_signal_not_generalized':p0['paired']['stanza-char']['homograph']},
         'planning_new_human_sample':{'recommended_approximately_independent_positions':4000,'further_double_coding_minimum_positions':800,'per_metric_scenarios':scenarios,
           'lower_confidence_bound':'Wilson two-sided 95% evaluated separately, conditional on approximately independent gold occurrences; distinct documents or dependency-aware equivalent required.',
           'purpose':'Power examples if real accuracy is already 99.5% and 98.8%; larger validation cannot repair a low-scoring model. New human labels and independent heldout selection; earlier 800 and 88 not reused.'},
         'public_aggregates_only':True,'no_new_rules_selected_from_old_holdout':True}
 for k in ('frequency_review',):assert k not in report
 base.put_json(out,report);print(base.dump(report),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('blind','stage7','dev-candidate','old-dev','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();run(a.blind,a.stage7,a.dev_candidate,a.old_dev,a.out)

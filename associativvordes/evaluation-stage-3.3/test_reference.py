import json, math, unittest
from decimal import Decimal
from itertools import product
from pathlib import Path
import reference as r

P=Path(__file__).parent
D=lambda x:Decimal(str(x))
C=lambda v:{"state":"present","lo":v,"hi":v}
A=json.loads((P/'control-cases.json').read_text())['arithmetic']

class Metrics(unittest.TestCase):
    def test_confusion_unknown_explicit_rejection(self):
        x=r.membership(A[10]['input'],frame_closed=True)
        for k,v in A[10]['expected'].items():
            if k in ('TP','FP','FN'):self.assertEqual(x['known_inclusion'][k],v)
        self.assertEqual(x['known_inclusion']['TN'],1)
        self.assertEqual(x['explicit_reject_TN'],0)
        self.assertEqual(x['unjudged_confirmed'],1)
        self.assertEqual(x['technical_failures'],1)
        self.assertIsNone(x['absolute_open_recall'])
        self.assertEqual(x['decisive_coverage_known'],1/3)
    def test_denominators(self):
        self.assertIsNone(r.binary(0,0,0,0)['F1'])
        self.assertIsNone(r.binary(0,0,1,1)['precision'])
        self.assertEqual(r.binary(0,0,1,1)['F1'],0)
        self.assertIsNone(r.binary(0,1,0,0)['recall'])
        self.assertIsNone(r.binary(1,0,0,0)['specificity'])
        self.assertIsNone(r.membership([])['prediction_judgment_coverage'])
    def test_duplicate_rejected(self):
        x={'id':'same','label':'confirmed','prediction':'confirmed'}
        with self.assertRaises(ValueError):r.membership([x,x])
    def test_partial_bounds_example(self):
        x=r.finite_bounds(**A[0]['input'])
        for k in ('precision','recall','F1','jaccard'):
            self.assertAlmostEqual(x[k]['lower'],A[0]['expected'][k][0])
            self.assertAlmostEqual(x[k]['upper'],A[0]['expected'][k][1])
    def test_partial_bounds_exhaustive_small_counts(self):
        # Exhaustive validation of corner formulas including zero denominators.
        for tp,fp,fn,tn,u,v in product(range(3),repeat=6):
            b=r.finite_bounds(tp,fp,fn,tn,u,v)
            xs=[r.binary(tp+i,fp+u-i,fn+j,tn+v-j) for i in range(u+1) for j in range(v+1)]
            for k,bb in b.items():
                z=[x[k] for x in xs if x[k] is not None]
                self.assertEqual(bb['lower'],min(z) if z else None)
                self.assertEqual(bb['upper'],max(z) if z else None)
                self.assertEqual(bb['undefined_possible'],len(z)<len(xs))
    def test_closed_set_guard(self):
        with self.assertRaises(ValueError):r.set_scores(['p'],['u'])
        s=r.set_scores(['p','q'],['p','x'],adjudicated_closed=True)
        self.assertEqual(s['precision'],.5)
        self.assertIsNone(s['specificity'])
    def test_alternatives(self):
        a=[{'id':'one','atoms':['a','b']},{'id':'two','atoms':['c','d']}]
        self.assertTrue(r.alternative_analysis(['c','d'],a)['exact'])
        self.assertIsNone(r.alternative_analysis(['x'],a)['exact'])
        self.assertFalse(r.alternative_analysis(['x'],a,exhaustive=True)['exact'])
        self.assertEqual(r.alternative_analysis(None,a)['status'],'missing')
    def test_channels(self):
        d=r.candidate_channels(['a','b','c'],{'exact':['a','x'],'etym':['a','b']})
        self.assertEqual(d['union_recall'],2/3)
        self.assertEqual(d['channels']['etym']['unique_recall'],1/3)
        self.assertEqual(d['missing_known'],['c'])
    def test_pair_scopes(self):
        rows=[{'scope':'family1:en','left':'x','right':'y','reference':'same','prediction':'different'},
              {'scope':'family2:en','left':'x','right':'y','reference':'different','prediction':'same'},
              {'scope':'family1:en','left':'a','right':'b','reference':'same','prediction':'unknown'}]
        x=r.pair_decisions(rows)
        self.assertEqual(x['known_false_merges'],1)
        self.assertEqual(x['known_explicit_false_splits'],1)
        self.assertEqual(x['known_inclusion']['FN'],2)
    def test_macro_null(self):
        x=r.macro_scores({'a':{'precision':1.},'b':{'precision':0.},'c':{'precision':None}})
        self.assertEqual(x['precision']['value'],.5)
        self.assertEqual(x['precision']['undefined_units'],1)
    def test_numeric_zero_unknown(self):
        x=r.numeric_errors([(0,2),(4,2),(None,7),(8,None)])
        self.assertEqual(x['MAE'],2)
        self.assertEqual(x['bias'],0)
        self.assertEqual(x['relative_denominator'],1)
        self.assertEqual(x['mean_absolute_relative_error'],.5)
        self.assertEqual(x['zero_mismatch'],1)
        self.assertEqual(x['coverage'],.5)
    def test_interval(self):
        self.assertTrue(r.interval_comparison((2,4),(1,5))['covers_reference'])
        self.assertTrue(r.interval_comparison((2,4),(5,6))['disjoint'])
        self.assertEqual(r.interval_comparison((2,4),(3,4))['undercoverage_width'],1)
        self.assertEqual(r.interval_comparison((2,None),(3,4))['status'],'unbounded_or_unknown')
    def test_calibration(self):
        v=r.confidence_scores([{'label':'confirmed','probability':.8},{'label':'rejected','probability':.2},{'label':'not_reviewed','probability':.99}])
        self.assertAlmostEqual(v['Brier'],.04)
        self.assertEqual(v['unknown_label_count'],1)
        self.assertTrue(r.confidence_scores([{'label':'confirmed','probability':0}])['log_loss_infinite'])

class NormativeOracle(unittest.TestCase):
    def test_F_endpoints(self):
        self.assertEqual(r.f_score(0),0)
        self.assertEqual(r.f_score(300),100)
        self.assertEqual(r.f_score(500),100)
        self.assertAlmostEqual(float(r.f_score(3)),100*math.log10(4)/math.log10(301))
        with self.assertRaises(ValueError):r.f_score(-1)
        with self.assertRaises(ValueError):r.f_score(None)
    def test_methodology_regulaer(self):
        x=r.frequency({'s':'subtitles','a':'normative','b':'normative','w':'web'},{'s':C(2.285175),'a':C(19.425828),'b':C(8.011577),'w':C(16.754638)})
        self.assertEqual(x['category_mean_IPM']['normative'],(D(13.7187025),D(13.7187025)))
        self.assertEqual(round(float(x['F'][0]),2),39.45)
        self.assertEqual(x['F'][0],x['F'][1])
    def test_frequency_order(self):
        x=r.frequency({'a':'normative','b':'normative'},{'a':C(12),'b':{'state':'complete_absent'}})
        self.assertEqual(x['category_mean_IPM']['normative'],(6,6))
        self.assertEqual(x['F'][0],r.f_score(6))
        self.assertNotEqual(x['F'][0],r.f_score(12)/2)
    def test_unknown_not_removed(self):
        x=r.frequency({'a':'subtitles','b':'normative'},{'a':C(12),'b':{'state':'unavailable'}})
        self.assertTrue(r.machine_close(x['F'][0],r.f_score(12)/2))
        self.assertTrue(r.machine_close(x['F'][1],(r.f_score(12)+100)/2))
        self.assertIsNone(x['weighted_IPM'][1])
        with self.assertRaises(ValueError):r.frequency({'a':'subtitles','b':'normative'},{'a':C(12)})
    def test_truncation_and_ambiguous(self):
        x=r.frequency({'a':'normative'},{'a':{'state':'truncated','hi':2}})
        self.assertEqual(x['F'],(0,r.f_score(2)))
        self.assertEqual(r.ipm_observation('ambiguous',lo=0,hi=7),(0,7))
        self.assertEqual(r.ipm_observation('unavailable'),(0,None))
        with self.assertRaises(ValueError):r.ipm_observation('complete_absent',hi=1)
    def test_affix_sum_first(self):
        def calc(v):
            return r.affix_frequency({'s':'subtitles'},[{'lemma_id':str(i),'model_id':str(i),'membership':'confirmed','correspondence':'admissible','observations':{'s':C(n)}} for i,n in enumerate(v)])
        a,b=calc([3]),calc([.6]*5)
        self.assertEqual(a,b)
        self.assertEqual(a['weighted_IPM'],(3,3))
        self.assertEqual(round(float(a['F'][0]),2),24.29)
        with self.assertRaises(ValueError):calc([.5]*6)
    def test_A_and_P(self):
        x=r.association(75,50)
        self.assertEqual(x['A'],75)
        self.assertEqual(x['bounds'],(50,75))
        self.assertEqual(r.p_bounds((60,60),x['bounds']),(30,45))
        self.assertEqual(r.association(75)['bounds'],(0,100))
        self.assertTrue(r.association(75)['preliminary'])
        self.assertIsNone(r.association(None)['A'])
        self.assertEqual(r.p_bounds((0,0),(0,100)),(0,0))
        with self.assertRaises(ValueError):r.association(101,50)
    def test_approx_threshold(self):
        self.assertEqual([r.approx_limit(i) for i in (0,3,4,5,6,8,9,12,16)],[None,None,1,1,2,2,2,3,4])
        self.assertEqual(r.levenshtein('regul','regl'),1)
        self.assertEqual(r.levenshtein('','a'),1)
    def test_representative_uncertain(self):
        a=[{'id':'a','F':[10,30],'membership':'confirmed'},{'id':'b','F':[20,40],'membership':'confirmed'}]
        self.assertEqual(r.possible_representatives(a,complete=True),{'possible':['a','b'],'certified':False,'status':'interval_unresolved'})
        a[0]['F']=[10,19]
        self.assertTrue(r.possible_representatives(a,complete=True)['certified'])
        self.assertFalse(r.possible_representatives(a,complete=False)['certified'])
        self.assertEqual(r.possible_representatives([{'id':'a','F':[40,40],'membership':'confirmed'},{'id':'b','F':[40,40],'membership':'confirmed'}],complete=True)['status'],'exact_tie')
        a.append({'id':'c','membership':'not_reviewed','F':[90,100]})
        self.assertFalse(r.possible_representatives(a,complete=True)['certified'])
    def test_stop_strict(self):
        args={'remaining_complete':True,'retained_lower_P':[60,55,50,45,40]}
        self.assertTrue(r.can_stop(**args,remaining_upper_F=[39]))
        self.assertFalse(r.can_stop(**args,remaining_upper_F=[40]))
        self.assertFalse(r.can_stop(**args,remaining_upper_F=[None]))
        self.assertFalse(r.can_stop(remaining_complete=False,retained_lower_P=[60,55,50,45,40],remaining_upper_F=[1]))
        self.assertTrue(r.can_stop(remaining_complete=True,retained_lower_P=[20],remaining_upper_F=[],exhausted=True))
    def test_support_tie_same_A(self):
        def z(i,F,A):return {'id':i,'model_id':i,'F':F,'A':A,'alphabetical_key':i,'membership':'confirmed'}
        self.assertEqual(r.choose_support([z('a',60,75),z('b',40,100)]),{'id':'a','P':45,'A':75})
        self.assertEqual(r.choose_support([z('a',60,50),z('b',40,75)])['id'],'b')
        self.assertEqual(r.choose_support([z('c',60,50),z('b',60,50)])['id'],'b')
    def test_top_five_ties_and_affix(self):
        a=[{'model_id':str(i),'F':100-i if i<4 else 96,'A':100,'alphabetical_key':str(i),'membership':'confirmed'} for i in range(7)]
        x=r.top_models_point(a)
        self.assertEqual(x['size'],5)
        self.assertTrue(r.valid_top_set(['0','1','2','3','6'],x))
        self.assertFalse(r.valid_top_set(['0','1','2','3','3'],x))
        b=[{'model_id':'x','F':100,'A':10,'alphabetical_key':'x','membership':'confirmed'},{'model_id':'y','F':50,'A':100,'alphabetical_key':'y','membership':'confirmed'}]
        self.assertEqual(r.top_models_point(b,route='affix')['selected'],['x','y'])
        self.assertEqual(r.top_models_point(b)['selected'],['y','x'])
    def test_top_five_support_not_lost_on_tie(self):
        a=[{'model_id':str(i),'F':60,'A':50,'alphabetical_key':str(i),'membership':'confirmed'} for i in range(6)]
        a[-1].update(F=40,A=75) # all P=30, last has highest A
        x=r.top_models_point(a)
        self.assertEqual(x['support_model_id'],'5')
        self.assertFalse(r.valid_top_set(['0','1','2','3','4'],x))
        self.assertTrue(r.valid_top_set(['0','1','2','3','5'],x))
    def test_aggregate_scenario(self):
        n={'en':100,'de':50,'fr':50}
        v=r.aggregate_support(n,{'en':{'P':45,'A':75},'de':{'P':30,'A':60}})
        self.assertEqual(v['FA'],40)
        self.assertEqual(v['Abar'],70)
        self.assertEqual(v['C'],D(.75))
        self.assertIsNone(r.aggregate_support(n,{})['FA'])
        self.assertEqual(r.aggregate_support(n,{})['C'],0)
        self.assertIsNone(r.aggregate_support(n,{},complete=False)['C'])
    def test_numeric_tolerance(self):
        self.assertTrue(r.machine_close(45+1e-14,45))
        self.assertFalse(r.machine_close(45.000001,45))
        self.assertFalse(r.machine_close(float('nan'),45))

class Statistics(unittest.TestCase):
    def test_ht_endpoints(self):
        x=r.stratified_ht({'en':{'N':100,'outcomes':[1,0,None,1],'design':'SRSWOR'},
                           'de':{'N':20,'outcomes':[1,0],'design':'SRSWOR'}})
        self.assertEqual(x['HT_total_endpoints'],[60,85])
        self.assertEqual(x['HT_proportion_endpoints'],[.5,85/120])
        self.assertIsNone(x['point_estimate'])
        self.assertIsNotNone(x['design_variance_endpoints'])
        self.assertIsNone(r.stratified_ht({'a':{'N':10,'outcomes':[1,1],'design':'SRSWOR'}})['design_variance_endpoints'])
    def test_wilson_and_power(self):
        self.assertIsNone(r.wilson(0,0))
        lo,hi=r.wilson(14,28)
        self.assertAlmostEqual((hi-lo)/2,.1736687254270653)
        self.assertEqual([r.zero_failure_min_n(x) for x in (.85,.9,.95,.98,.995)],[19,29,59,149,598])
        self.assertEqual(next(n for n in range(1,100) if r.sign_power(n,.7)>=.8),49)
    def test_group_sign(self):
        v=r.exact_sign_test([.1,.2,.3,.4,.5,.6,0])
        self.assertEqual(v['ties'],1)
        self.assertEqual(v['p_two_sided'],.03125)
        self.assertIsNone(r.exact_sign_test([0,0])['p_two_sided'])
    def test_bootstrap(self):
        d={'g1':.02,'g2':.03,'g3':-.01}
        self.assertIsNone(r.paired_group_bootstrap(d)['CI'])
        a=r.paired_group_bootstrap(d,replicates=1000,design_eligible=True)
        b=r.paired_group_bootstrap(dict(reversed(list(d.items()))),replicates=1000,design_eligible=True)
        self.assertEqual(a,b)
        self.assertIsNone(r.paired_group_bootstrap({'a':1.,'b':1.},design_eligible=True)['CI'])
    def test_holm(self):
        h=r.holm({'a':.01,'b':.03,'c':.2})
        self.assertAlmostEqual(h['a']['adjusted_p'],.03)
        self.assertAlmostEqual(h['b']['adjusted_p'],.06)
        self.assertTrue(h['a']['reject']);self.assertFalse(h['b']['reject'])
    def test_quantile(self):
        self.assertEqual(r.quantile_nearest_rank([1,2,3,4,5],.95),5)
        self.assertIsNone(r.quantile_nearest_rank([],.5))
    def test_gate_never_auto_pass(self):
        self.assertEqual(r.acceptance_gate(estimate=.99,lower_bound=.96,minimum=.95,eligible=True),'proposed_not_approved')
        self.assertEqual(r.acceptance_gate(estimate=.99,lower_bound=.96,minimum=.95,eligible=False,approved=True),'not_assessable')
        self.assertEqual(r.acceptance_gate(estimate=.99,lower_bound=.94,minimum=.95,eligible=True,approved=True),'not_demonstrated')
        self.assertEqual(r.acceptance_gate(estimate=.99,lower_bound=.96,minimum=.95,eligible=True,approved=True),'pass')
        self.assertEqual(r.acceptance_gate(estimate=1.,lower_bound=.99,minimum=.95,eligible=True,approved=True,hard_violations=1),'fail_hard')

if __name__=='__main__':unittest.main()

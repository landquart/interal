import json, math, tempfile, unittest
from decimal import Decimal,localcontext
from pathlib import Path
from automatic_frequency import (affix_frequency,intersect,interval,lexical_profile,observation,p_bounds,recalc,score,top_five_bounds,check,scan)
from recover_legacy_frequency_sources import extract

def cfg():return {'s1':{'category':'subtitles','sha256':'a'},'s2':{'category':'subtitles','sha256':'b'},'n':{'category':'normative','sha256':'c'},'w':{'category':'web','sha256':'d'}}
def raw():return {s:{'IPM':[0,10]} for s in cfg()}
class FrequencyTests(unittest.TestCase):
    def test_formula_independent_decimal(self):
        obs={'s1':[0,100],'s2':[20,200],'n':[30,30],'w':[3,3]}
        f,c=recalc(cfg(),obs)
        with localcontext() as ctx:
            ctx.prec=50
            def oracle(x):return min(Decimal(100),Decimal(100)*Decimal(1+x).ln()/Decimal(301).ln())
            self.assertAlmostEqual(f[0],float((oracle(10)+oracle(30)+oracle(3))/3),12)
            self.assertAlmostEqual(f[1],float((oracle(150)+oracle(30)+oracle(3))/3),12)
        self.assertEqual(c['subtitles']['mean_IPM'],[10,150])
    def test_full_weights(self):
        s=cfg()|{'m':{'category':'mixed'}};f,c=recalc(s,{k:[300,300] if k=='m' else [0,0] for k in s});self.assertAlmostEqual(f[0],10);self.assertEqual(f[0],f[1])
    def test_unknown_not_renormalized(self):
        f,c=recalc(cfg(),{'s1':[0,None],'s2':[0,0],'n':[0,0],'w':[0,0]});self.assertEqual(f[0],0);self.assertAlmostEqual(f[1],100/3);self.assertIsNone(c['subtitles']['mean_IPM'][1])
    def test_source_set(self):
        with self.assertRaises(ValueError):recalc(cfg(),{'s1':[0,1]})
    def test_absence(self):
        for coverage,cutoff,available,expect in [('full',None,True,[0,0]),('truncated',.01,True,[0,.01]),('truncated',None,True,[0,None]),('unknown',None,True,[0,None]),('full',None,False,[0,None])]:
            self.assertEqual(observation({'coverage':coverage,'cutoffIpm':cutoff},'word',[],available,str.lower)['IPM'],expect)
    def test_spelling_homonym(self):
        a=observation({'coverage':'full'},'word',[('1','word',7)],True,str.lower);self.assertEqual(a['IPM'],[0,7]);self.assertEqual(a['observed_exact_spelling_IPM'],7)
    def test_variant_does_not_close(self):
        a=observation({'coverage':'full'},'cote',[('1','cote',2),('2','côté',5)],True,str.lower);self.assertEqual(a['IPM'],[0,None]);self.assertEqual(a['observed_exact_spelling_IPM'],2)
    def test_source_floor(self):
        a=lexical_profile('id','en','word',raw(),cfg(),[],True,{},[{'source':'n','IPM':[3,None]}]);self.assertEqual(a['IPM']['n'],[3,10]);self.assertTrue(a['typed_frequency']);self.assertFalse(a['sense_IPM_certified'])
    def test_conflict(self):
        a=lexical_profile('id','en','word',raw(),cfg(),[],True,{},[{'source':'n','IPM':[11,None]}]);self.assertEqual(a['F'],[0,100]);self.assertFalse(a['typed_frequency']);self.assertEqual(len(a['conflicts']),1)
    def test_legacy_reuse(self):
        a=lexical_profile('id','en','word',raw(),cfg(),[('scope',[1,9],True,[])],False,{},[]);self.assertEqual(a['F'][0],0);self.assertFalse(a['typed_frequency']);self.assertEqual(a['legacy_F_constraints'],[])
    def test_source_lane_lock(self):
        lane={'lane':'typed','source_intervals':[{'source':'n','ipm':[2,4]}]};old=[('scope',[0,100],True,[lane])]
        a=lexical_profile('id','en','word',raw(),cfg(),old,False,{'n':{'sha256':'different'}},[]);self.assertEqual(a['IPM']['n'],[0,10])
        a=lexical_profile('id','en','word',raw(),cfg(),old,False,{'n':{'sha256':'c'}},[]);self.assertEqual(a['IPM']['n'],[2,4])
    def test_score_cap(self):self.assertEqual(score(999),100);self.assertEqual(score(0),0)
    def test_p_and_tie(self):
        self.assertEqual(p_bounds([10,20],[30,40]),[3,8]);r=top_five_bounds({str(i):[4,4] for i in range(6)});self.assertTrue(all(x['possible_top5'] and not x['certain_in_finite_top5'] for x in r.values()))
    def test_affix_sum_first(self):
        s={'n':{'category':'normative'}};rr=[dict(lexeme=str(i),model=str(i),membership='confirmed',correspondence='admissible',IPM={'n':[9,9]}) for i in range(2)];self.assertEqual(affix_frequency(s,rr)[0],[score(18)]*2)
        with self.assertRaises(ValueError):affix_frequency(s,rr+rr[:1])
    def test_interval_invalid(self):
        for v in ([1,0],[-1,0],[0,float('nan')],[True,1]):
            with self.assertRaises(ValueError):interval(v)
        self.assertIsNone(intersect([0,2],[3,None]))
    def test_recover_formats(self):
        for r in ({'source_id':'n','lexical_lower_IPM':3},{'source':'n','typed_corpus_ipm':'3'},{'source':'n','lower_ipm':3},{'source':'n','ipm':3},{'observations':[{'source':'n','ipm':3}]},{'typed_corpus_counts':[{'source':'n','exact_IPM':'3'}]}):self.assertEqual(extract(r),[('n',3)])
    def test_digest_failure_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.json';p.write_text('{}')
            with self.assertRaises(ValueError):check(p,'0'*64)
            with self.assertRaises(FileNotFoundError):scan({},p.with_suffix('.missing'),set(),str.lower,None,None,False)
            self.assertEqual(scan({},p.with_suffix('.missing'),set(),str.lower,None,None,True),({},'unavailable'))
if __name__=='__main__':unittest.main()

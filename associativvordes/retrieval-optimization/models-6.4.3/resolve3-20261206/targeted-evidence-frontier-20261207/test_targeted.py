import unittest, math
from targeted import project,threshold,frontier,plan_model
from full_scan import recalc

def cfg(*cats):return {str(i):{'category':c} for i,c in enumerate(cats)}
class Tests(unittest.TestCase):
 def test_f_cap_inversion(self):
  c=cfg('web');b={'0':[0,None]};f=[0,recalc(c,{'0':[4,4]})[0][1]];r=project(b,c,f);self.assertLessEqual(r['0'][1],4.000001);self.assertGreaterEqual(r['0'][1],4)
 def test_f_floor(self):
  c=cfg('web');b={'0':[0,10]};f=[recalc(c,{'0':[4,4]})[0][0],100];r=project(b,c,f);self.assertGreaterEqual(r['0'][0],3.999999);self.assertLessEqual(r['0'][0],4)
 def test_same_category_mean(self):
  c=cfg('web','web');b={'0':[0,None],'1':[4,4]};f=[0,recalc(c,{'0':[6,6],'1':[4,4]})[0][1]];r=project(b,c,f);self.assertGreaterEqual(r['0'][1],6);self.assertLessEqual(r['0'][1],6.000002)
 def test_saturated_upper(self):self.assertEqual(project({'0':[0,None]},cfg('web'),[0,100]),{'0':[0,None]})
 def test_unknown_other_blocks_lower(self):self.assertEqual(project({'0':[0,None],'1':[0,None]},cfg('web','web'),[30,100]),{'0':[0,None],'1':[0,None]})
 def test_raise_strict(self):
  c=cfg('web');b={'0':[0,10]};F=recalc(c,b)[0];t=recalc(c,{'0':[4,4]})[0][0];q=threshold(b,c,F,'0',t,'raise');self.assertGreater(q,4)
 def test_lower_strict(self):
  c=cfg('web');b={'0':[0,10]};F=recalc(c,b)[0];t=recalc(c,{'0':[4,4]})[0][0];q=threshold(b,c,F,'0',t,'lower');self.assertLess(q,4)
 def test_impossible_threshold(self):
  c=cfg('web');b={'0':[0,4]};F=recalc(c,b)[0];self.assertIsNone(threshold(b,c,F,'0',F[1],'raise'))
 def test_one_source_frontier(self):
  c=cfg('web');a={'0':[0,10]};b={'0':[4,4]};p={'a':recalc(c,a)[0],'b':recalc(c,b)[0]};fs={i:{s:frontier(v,c,p[i],s) for s in ('raise','lower')} for i,v in [('a',a),('b',b)]};self.assertEqual(plan_model(p,fs)['minimum_pairs_optimistic'],1)
 def test_exact_tie(self):
  c=cfg('web');a={'0':[4,4]};p={i:recalc(c,a)[0] for i in ('a','b')};fs={i:{s:frontier(a,c,p[i],s) for s in ('raise','lower')} for i in p};self.assertIsNone(plan_model(p,fs)['minimum_pairs_optimistic'])
if __name__=='__main__':unittest.main()

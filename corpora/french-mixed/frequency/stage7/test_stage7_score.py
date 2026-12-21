"""Synthetic unit tests of the exact locked score, not corpus examples or validation results."""
import argparse, contextlib, io, json, pathlib, tempfile, unittest
import stage7_score as s

class TestLockedScore(unittest.TestCase):
 def test_validity_and_normalization(self):
  self.assertEqual(s.lab({'status':'decidable','lemmas':['a\u0300','l’un'],'upos':['ADP','PRON']}),(("à","l'un"),('ADP','PRON')))
  for w in ({'status':'abstain'},{'status':'decidable','lemmas':['x'],'upos':['INVALID']},{'status':'decidable','lemmas':['x'],'upos':[]}): self.assertIsNone(s.lab(w))
 def run_q(self,root,evidence='model_in_corpus'):
  base=[{'uid':str(i),'cluster':'c'+str(i),'stratum':'a' if i<2 else 'b','weight':[1,1,2,2][i]} for i in range(4)]
  def r(i,a,p): return dict(uid=str(i),status='decidable',lemmas=a,upos=p)
  a=[r(0,['de','le'],['ADP','DET']),r(1,['de'],['ADP']),r(2,['t'],['NOUN']),r(3,['m'],['NOUN'])]; b=[*a[:3],r(3,['n'],['NOUN'])]; pred=[a[0],r(1,['d'],['ADP']),a[3]]
  def put(name,rows):
   p=root/name;p.write_text(''.join(json.dumps(z)+'\n' for z in rows),encoding='utf-8');return p
  k=put('key',base);p=put('p',pred);vs=[put('v1',a),put('v2',b)];o=root/'s.json'
  with contextlib.redirect_stdout(io.StringIO()):s.main(argparse.Namespace(keys=k,predictions=p,votes=vs,out=o,seed=2645,boot=41,evidence=evidence))
  return json.loads(o.read_text())
 def test_missing_and_no_consensus_retained(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);t=self.run_q(root); self.assertEqual(t,self.run_q(root));v=t['representative_holdout']['values'];self.assertEqual(t['representative_holdout']['positions'],4);self.assertEqual(t['conditional_on_reference_agreement']['positions'],3);self.assertEqual(t['status_counts'],{'unresolved':1,'missing_prediction':1});self.assertAlmostEqual(v['lemma']['estimate'],1/6);self.assertAlmostEqual(v['upos']['estimate'],2/6);self.assertAlmostEqual(v['joint']['estimate'],1/6);self.assertAlmostEqual(v['boundary']['estimate'],2/6);self.assertFalse(t['numeric_gate_met']);self.assertFalse(t['human_acceptance'])
 def test_one_sided_wilson(self):
  self.assertEqual(s.wbound(.5,0),0);self.assertAlmostEqual(s.wbound(1,100),1/(1+s.Z*s.Z/100));self.assertGreater(s.wbound(.99,1000),s.wbound(.99,100))
if __name__=='__main__':unittest.main()

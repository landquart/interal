import json, pathlib as P, unittest, os, collections as C
from finalize_audit import walk, groups
from scope_review import idmap, GROUPS, PROVISIONAL, reading
from redo_audit import rows, sha
ROOT=P.Path(os.environ.get('INTERAL_STAGE641_RESULT', P.Path(__file__).parent))
class Tests(unittest.TestCase):
 def test_no_uncertain_or_cognate_path(self):
  g={'keyword':'borrowed','terms':[{'lang':'enm','term':'old','children':[{'keyword':'derived','terms':[{'lang':'la','term':'root'}]}]},{'lang':'la','term':'no','is_uncertain':True},{'lang':'la','term':'missing','status':'missing'}]}
  self.assertEqual([[n['term'] for n in p] for p in walk(g)],[['old'],['old','root']]);self.assertEqual(list(walk({'keyword':'cognate','terms':[{'lang':'la','term':'root'}]})),[])
 def test_historical_intermediate_and_explicit_modifiers(self):
  class Parser:
   @staticmethod
   def tree_groups(t):return []
  t={'name':'ety','args':{'1':'es','2':':der','3':'la:actio<alt:actionem>'}}
  g=list(groups(t,'es',Parser));self.assertEqual(len(g),1);self.assertEqual(list(walk(g[0][1]))[0][0]['term'],'actio');self.assertEqual(list(groups(t,'it',Parser)),[])
 def test_scope_and_reading(self):
  w={'pos':'noun','glosses':[['one'],['another']]};self.assertEqual(reading(w,{'pos':'noun','gloss':'one'}),[0]);self.assertFalse(reading(w,{'pos':'verb','gloss':'one'}));self.assertFalse(reading(w,{'pos':'noun','gloss':'near one'}))
 def test_prior_dispositions(self):
  a=idmap(GROUPS);p=idmap(PROVISIONAL);self.assertEqual(len(a),140);self.assertEqual(len(p),45);self.assertTrue(all(a[i]=='stage11_provisional_evidence' for i in p))
 def test_receipts(self):
  for d in ('results','final','scope_review'):
   r=json.loads((ROOT/d/'receipt.json').read_text());self.assertFalse(r['production_changed']);self.assertFalse(r['independent_test_used'])
   for name,h in r['output_pins'].items():self.assertEqual(sha(ROOT/d/name),h)
 def test_full_scope_census_and_guard(self):
  a=list(rows(ROOT/'scope_review/diagnostic-800.jsonl'));b=list(rows(ROOT/'results/audit-567.jsonl'));c=list(rows(ROOT/'final/candidate-routes.jsonl'))
  self.assertEqual(len(a),len({x['id'] for x in a}));self.assertEqual(len(a),800);self.assertEqual(len(b),len({x['id'] for x in b}));self.assertEqual(len(b),567);self.assertEqual(len({x['id'] for x in a}&{x['id'] for x in b}),555)
  self.assertTrue(all(x['scientific_label'] is None and not x['membership_changed'] for x in a+b));self.assertEqual(sum(x['new_nonexcluded_route'] for x in a),74);self.assertFalse(any(x['owner_excluded'] and x['new_nonexcluded_route'] for x in a));self.assertEqual(sum(x['owner_excluded'] for x in a),13)
  self.assertEqual(len(c),len({(x['query'],x['language'],x['word']) for x in c}));self.assertEqual(len(c),144);self.assertTrue(all(x['status']=='candidate_only' and x['witnesses'] for x in c))
  self.assertTrue(all(w['source']['sha256'] and w['path'] and w['template_slot']>=0 for x in c for w in x['witnesses']))
 def test_metric_arithmetic(self):
  r=json.loads((ROOT/'final/receipt.json').read_text());self.assertEqual(sum(x['final_combined'] for x in r['by_language'].values()),r['final_combined']);self.assertEqual(sum(x['total'] for x in r['by_language'].values()),7108);self.assertEqual(r['final_combined'],6506)
if __name__=='__main__':unittest.main()

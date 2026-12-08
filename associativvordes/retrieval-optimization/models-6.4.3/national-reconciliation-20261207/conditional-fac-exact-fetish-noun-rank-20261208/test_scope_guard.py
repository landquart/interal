import copy,json,unittest
from pathlib import Path
from apply import verify_article
class Guard(unittest.TestCase):
 def setUp(self):
  self.a=next(x for x in json.loads(Path(__file__).with_name('article-extract.json').read_text()) if x['word']=='fetishism')
  self.z={'supplementary_slots':[],'slots':[{'source':[self.a['edition'],self.a['line'],i,self.a['raw_sha256'],s['id']],'glosses':s['glosses'],'proofs':[],'form_of':None,'alt_of':None}for i,s in enumerate(self.a['senses'])]}
 def test_all_and_only_exact_readings(self):
  self.assertEqual(len(verify_article(self.a,self.z,'-ism',3)),3)
  for change in ('partial','false_sense','earlier_proof'):
   z=copy.deepcopy(self.z)
   if change=='partial':z['slots'].pop()
   if change=='false_sense':z['slots'][0]['source'][4]='wrong'
   if change=='earlier_proof':z['slots'][1]['proofs']=['keep']
   with self.assertRaises(ValueError):verify_article(self.a,z,'-ism',3)

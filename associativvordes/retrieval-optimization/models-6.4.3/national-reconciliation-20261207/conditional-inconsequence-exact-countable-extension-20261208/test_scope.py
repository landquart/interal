import copy,json,unittest
from pathlib import Path
from apply import exact
class Test(unittest.TestCase):
 def setUp(self):self.d=json.loads(Path(__file__).with_name('input.json').read_text())
 def test_exact_instance_relation_and_citation(self):
  self.assertTrue(exact(self.d))
  for path,value in [(('ned','sense'),'4'),(('ned','ordered_relation'),'same spelling only'),(('bacon','lemma_form'),'inconsequence')]:
   a=copy.deepcopy(self.d);a['sources'][path[0]][path[1]]=value;self.assertFalse(exact(a))
 def test_no_scope_inheritance(self):
  a=copy.deepcopy(self.d);a['source'][2]=0;self.assertFalse(exact(a))

import copy,json,unittest
from pathlib import Path
from apply import exact
class Test(unittest.TestCase):
 def setUp(self):
  self.d=json.loads(Path(__file__).with_name('input.json').read_text())
 def test_correct_dated_abstract(self):
  self.assertTrue(exact(self.d))
  for path,value in [(('ramus','year'),1670),(('ramus','printed_page'),70),(('fraunce','tcp_id'),'OTHER')]:
   a=copy.deepcopy(self.d);a['sources'][path[0]][path[1]]=value;self.assertFalse(exact(a))
 def test_no_scope_inheritance(self):
  a=copy.deepcopy(self.d);a['source'][2]=1;self.assertFalse(exact(a))
  a=copy.deepcopy(self.d);a['sources']['countable_left_open']=False;self.assertFalse(exact(a))

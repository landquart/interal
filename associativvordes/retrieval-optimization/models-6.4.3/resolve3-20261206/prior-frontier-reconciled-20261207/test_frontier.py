import unittest
from reconcile_frontier import reconcile_row
class Frontier(unittest.TestCase):
 def test_all_origins(self):
  a=[('m','f','en',{'archive_open':[{'scope':None,'word':'x','upper_F':99},{'scope':None,'word':'y','upper_F':99}]})]
  self.assertEqual(reconcile_row(['archive_open',None,90],a,{('en','x'):{'F_upper':20}}, {})[0],90)
  self.assertEqual(reconcile_row(['archive_open',None,90],a,{('en','x'):{'F_upper':20},('en','y'):{'F_upper':55}}, {})[0],55)
 def test_exact_scope(self):
  a=[('m','f','en',{'archive_open':[{'scope':'s','word':'x','upper_F':99}]})]
  for scope in [('i','wrong','en','x',1),('i','f','fr','x',1),('i','f','en','y',1)]:
   self.assertEqual(reconcile_row(['archive_open','s',90],a,{}, {'s':scope})[0],90)
  self.assertEqual(reconcile_row(['archive_open','s',90],a,{}, {'s':('i','f','en','x',1)})[0],1)
 def test_unmatched_and_monotonic(self):
  a=[('m','f','en',{'archive_open':[{'scope':None,'word':'x','upper_F':99}]})]
  self.assertEqual(reconcile_row(['archive_open','unknown',90],a,{}, {})[0],90)
  self.assertEqual(reconcile_row(['unknown',None,90],a,{}, {})[0],90)
  self.assertEqual(reconcile_row(['archive_open',None,10],a,{('en','x'):{'F_upper':20}}, {})[0],10)
 def test_prior_cap_rules_out_origin(self):
  a=[('m','f','en',{'archive_open':[{'scope':None,'word':'x','upper_F':5},{'scope':None,'word':'y','upper_F':99}]})]
  v,opts,_=reconcile_row(['archive_open',None,20],a,{('en','y'):{'F_upper':10}}, {})
  self.assertEqual(v,10);self.assertEqual(len(opts),1)
if __name__=='__main__':unittest.main()

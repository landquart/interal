import unittest, tempfile, collections, json, subprocess, sys
from pathlib import Path
from split import groups, assign, norm, folded, J, H, dump
from project import log_access

class Tests(unittest.TestCase):
    def test_transitive(self):
        gs,pairs,keys=groups(['a','b','c','d'],{('word','x'):{'b','a'},('article','y'):{'b','c'}})
        self.assertEqual(gs,[['a','b','c'],['d']])
        self.assertEqual(len(pairs),2)
        self.assertEqual(len(keys),2)
    def test_permutation(self):
        a={('word','x'):{'b','a'},('article','y'):{'b','c'}}
        self.assertEqual(groups(['a','b','c'],a),groups(['c','a','b'],dict(reversed(list(a.items())))))
    def test_forced_group(self):
        g=[['a','b'],['c'],['d'],['e']]
        f={x:collections.Counter({'families:all':1,'kind:root':1}) for x in 'abcde'}
        v,m=assign(g,f,{'a'},2)
        self.assertEqual(len(v),2)
        self.assertFalse(v&{'a','b'})
        self.assertEqual((v,m),assign(list(reversed(g)),f,{'a'},2))
    def test_normalization(self):
        self.assertEqual(norm(' E\u0301 '),'é')
        self.assertEqual(folded('É'),'e')
    def test_access_denied(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            cmd=[sys.executable,str(Path(__file__).with_name('project.py')),'--checkpoint',d,'--partition',d,'--output',str(p/'out'),'--access-log',str(p/'log'),'--split','internal_validation','--role','developer','--actor','test']
            res=subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(res.returncode,0)
            self.assertIn('Access denied',res.stderr)
            self.assertFalse((p/'log').exists())
    def test_log_chain(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);dump(p/'manifest',{'version':1})
            log_access(p/'log','developer','development',p/'manifest','test')
            log_access(p/'log','evaluator','internal_validation',p/'manifest','test')
            rows=[json.loads(s) for s in (p/'log').read_text().splitlines()]
            self.assertEqual(rows[1]['previous_sha256'],rows[0]['record_sha256'])
            self.assertEqual(rows[0]['manifest_sha256'],H(p/'manifest'))
            rows[0]['actor']='changed'
            (p/'log').write_text('\n'.join(json.dumps(x) for x in rows)+'\n')
            with self.assertRaises(AssertionError):
                log_access(p/'log','developer','development',p/'manifest','test')
    def test_frozen_manifest(self):
        m=J(Path(__file__).parent/'results/manifest.json')
        a=m['allocation'];self.assertEqual(len(a),140)
        self.assertEqual(len({x['family_id'] for x in a}),140)
        self.assertFalse(m['independent_test_families'])
        g=collections.defaultdict(set)
        for x in a:
            g[x['group_id']].add(x['split'])
            self.assertFalse(x['blind_test_eligible'])
            if x['prior_specific_use_or_overlap']:self.assertEqual(x['split'],'development')
        self.assertTrue(all(len(v)==1 for v in g.values()))
        self.assertEqual(len(g),100)

if __name__=='__main__':unittest.main()

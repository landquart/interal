"""Verify the exact corpus continuation publication (no global acceptance)."""
import gzip
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).parent/'corpus-review-20261206'
def rows(path):
    with gzip.open(ROOT/path,'rt',encoding='utf8') as f:
        return [json.loads(x) for x in f]

class CorpusPublication(unittest.TestCase):
    def test_published_payloads(self):
        manifest=json.loads((ROOT/'publication.json').read_text())
        self.assertFalse(manifest['stage_completed'])
        self.assertEqual(len(manifest['files']),32)
        for name,meta in manifest['files'].items():
            p=ROOT/name
            self.assertEqual(p.stat().st_size,meta['bytes'])
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),meta['sha256'])
            if name.endswith('.py'):
                compile(p.read_bytes(),str(p),'exec')
    def test_corpus_intervals_and_rank(self):
        parts=[rows('proof/'+s+'/index.jsonl.gz') for s in ('ru-upper-1','lemma-upper-1','dlex-upper-1')]
        self.assertEqual([len(x) for x in parts],[97,633,1291])
        pairs=[(x['lexeme'],x['source']) for part in parts for x in part]
        self.assertEqual(len(set(pairs)),2021)
        self.assertTrue(all(not r['sense_IPM_certified'] and r['IPM'][0]==0 and r['IPM'][1]>=0 for part in parts for r in part))
        ranks=rows('rank/model-audit.jsonl.gz')
        self.assertEqual(len(ranks),3694)
        self.assertEqual(sum(bool(x['admitted_finite_winner']) for x in ranks),1198)
        self.assertEqual(sum(bool(x['captured_finite_winner']) for x in ranks),186)
        self.assertFalse(any(x['global_certified'] for x in ranks))
        self.assertTrue(all(x['A']==[0,100] for x in ranks))
        a=json.loads((ROOT/'acceptance.json').read_text())
        self.assertEqual(a['frequency_rollup']['unknown_uppers'],13031)
        self.assertEqual(a['frequency_rollup']['contextual_lower_bounds'],268)
        self.assertFalse(a['stage_completed'])
    def test_residual_and_scenarios(self):
        s=rows('residual/scope-audit.jsonl.gz')
        self.assertEqual(len({r['scope'] for r in s}),86)
        self.assertEqual(sum(r['protected'] for r in s),21)
        self.assertEqual(sum(sum(not c['strictly_dominated'] for c in r['current_model_comparisons']) for r in s),429)
        self.assertFalse(any(r['objective_exhaustion_proven'] for r in s))
        top=rows('rank/family-language-top5.jsonl.gz')
        self.assertEqual(len(top),672)
        self.assertEqual(sum(not x['unique_finite_top5'] for x in top),302)
        h=json.loads((ROOT/'rank/heritage-rank-scenarios.json').read_text())
        self.assertEqual(len(h['preferred']),2)
        self.assertEqual(len(h['alternative']),1)
        nav=json.loads((ROOT/'rank/nav-boundary-sensitivity.json').read_text())
        self.assertEqual(sum(len(x['earlier_scopes']) for x in nav),22)
        self.assertTrue(all(x['counterfactual_no_documented_candidate'] for x in nav))
        self.assertTrue(all(x['membership_changes']==0 for x in nav))
if __name__=='__main__':unittest.main()

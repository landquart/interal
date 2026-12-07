import importlib
import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from integrate_national_competitor_evidence import aligned_source, canonical_model
from reconcile_national_formation import BASE, analyze, digest

class Validation(unittest.TestCase):
    def test_exact_sense_gate(self):
        r={'word':'quickly','pos':'adv','dictionary_sense':'s1',
           'dictionary_glosses':['In a quick manner.'],'national_edge':'From quick + -ly.',
           'base':{'word':'quick'}}
        entry={'lang_code':'en','word':'quickly','pos':'adv',
               'etymology_text':r['national_edge'],
               'senses':[{'id':'s1','glosses':r['dictionary_glosses']}]}
        self.assertTrue(aligned_source(entry,r))
        self.assertFalse(aligned_source(entry|{'pos':'adj'},r))
        self.assertFalse(aligned_source(entry|{'word':'quickley'},r))
        self.assertFalse(aligned_source(entry|{'etymology_text':'From quack + -ly.'},r))
        self.assertFalse(aligned_source(entry|{'senses':entry['senses']*2},r))
        multi=entry|{'senses':entry['senses']+[{'id':'s2','glosses':['Other meaning.']}]}
        self.assertFalse(aligned_source(multi,r))
        self.assertTrue(aligned_source(multi,r|{'dictionary_sense_slot':0}))
        self.assertFalse(aligned_source(multi,r|{'dictionary_sense_slot':1}))
        self.assertFalse(aligned_source(entry|{'senses':entry['senses']*2},r|{'dictionary_sense_slot':0}))
        self.assertFalse(aligned_source(entry|{'senses':[entry['senses'][0]|{'id':'s2'}]},r))
        self.assertFalse(aligned_source(entry|{'senses':[entry['senses'][0]|{'form_of':[{}]}]},r))
        self.assertFalse(aligned_source(entry|{'senses':[entry['senses'][0]|{'alt_of':[{}]}]},r))
    def test_alias_exact(self):
        k='stage643:model:ver:en:latin-pivot:uerax'
        self.assertEqual(canonical_model(k),k.replace('uerax','verax'))
        self.assertEqual(canonical_model(k.replace(':en:',':de:')),k.replace(':en:',':de:'))
    def test_actual_projections(self):
        details=[]
        for lane in BASE:
            p=Path('current',lane,'index.sqlite')
            self.assertEqual(digest(p),BASE[lane])
            with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
                a=analyze(db)
                self.assertEqual([a['summary'][l]['active_with_binding'] for l in ['en','de','ru']], [1510,1358,846])
                self.assertEqual(len(a['residual']),36)
                self.assertEqual(len(a['archives']),23)
                for id,status in [(11844,'prior_exclusion_preserved'),(10119,'integrated_exact_owner_alias'),
                    (3932,'archive_identity_mismatch_no_active_model'),(12987,'documented_same_formation_on_hold'),
                    (4210,'historical_alternatives_not_resolved')]:
                    self.assertEqual(a['residual'][f'et11:membership:{id}']['status'],status)
                details.append(a)
        self.assertEqual(*details)

if __name__=='__main__': unittest.main()

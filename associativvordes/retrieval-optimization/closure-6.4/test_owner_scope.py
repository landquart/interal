import json,pathlib as P,sqlite3,tempfile,unittest
from owner_scope import check_payload,stable,sha
from effective_scope import connect,lookup,route
R=P.Path(__file__).parent
class OwnerAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Compact published ledger retains all exact identity fields and decisions.
        full=R/'owner-decisions.json';cls.p=json.loads((full if full.exists() else R/'owner-decisions-published.json').read_text());cls.receipt=json.loads((R/'owner-receipt.json').read_text());cls.by={x['word']:x for x in cls.p['entries']}
    def test_scoped_decisions(self):
        self.assertEqual(check_payload(self.p),{'eligible':10,'excluded':6})
    def test_transfers(self):
        for w,old,new in [('Justiz','jur','just'),('justicia','jur','just'),('citoyen','civ','cit'),('Donator','da','don'),('donation','da','don')]:
            x=self.by[w];self.assertEqual(x['from_family'],'et11:family:'+old);self.assertEqual(x['to_family'],'stage64:owner-family:'+new);self.assertEqual([d['status'] for d in x['decisions']],['excluded','eligible']);self.assertIsNone(x['decisions'][1]['model_id'])
    def test_same_family_and_exclusion(self):
        for w,f in [('ciudadano','civ'),('dandelion','dent'),('банкротство','rup'),('deliver','liber'),('altruistisch','alter')]:
            x=self.by[w];self.assertEqual(x['to_family'],'et11:family:'+f);self.assertEqual([d['status'] for d in x['decisions']],['eligible'])
        self.assertEqual(self.by['Croissant']['decisions'][0]['status'],'excluded');self.assertIsNone(self.by['Croissant']['to_family'])
    def test_base_role(self):
        self.assertEqual({x['word'] for x in self.p['base_variants']},{'peace','abrir','muovere'});self.assertTrue(all(x['model_id'] is None and not x['derivative_review_eligible'] for x in self.p['base_variants']));self.assertEqual(sum(self.receipt['base_role_census'].values()),492)
    def test_freeze_and_queue(self):
        self.assertEqual(self.receipt['old_unresolved']-self.receipt['resolved_old_unresolved'],self.receipt['remaining_unresolved']);self.assertEqual(sum(self.receipt[k] for k in ('remaining_derivative_candidates','remaining_base_classification','remaining_role_unresolved')),self.receipt['remaining_unresolved']);self.assertFalse(self.receipt['reference_changed']);self.assertFalse(self.receipt['production_changed']);self.assertFalse(self.receipt['independent_test_available'])
    def test_no_scope_leak_fixture(self):
        # Isolated fixture: same spelling, unrelated sense and family must remain untouched.
        with tempfile.TemporaryDirectory() as t:
            t=P.Path(t);old=t/'old.sqlite';ov=t/'ov.sqlite';c=sqlite3.connect(old);c.execute('create table decision(id text primary key,family text,language text,lemma text,sense text,eligibility text)');c.executemany('insert into decision values (?,?,?,?,?,?)',[('old1','et11:family:jur','de','Justiz','judicial power','unresolved'),('old2','et11:family:jur','de','Justiz','another sense','eligible'),('old3','et11:family:other','de','Justiz','judicial power','eligible')]);c.commit();c.close()
            c=sqlite3.connect(ov);c.executescript('create table family(id text,payload text);create table owner_entry(id text,language text,word text,payload text);create table decision(id text,entry_id text,family_id text,payload text);create table supersedes(prior_id text);create table role_routing(id text,payload text);');x=self.by['Justiz'];c.execute('insert into family values (?,?)',(x['to_family'],json.dumps({'form':'just'})));c.execute('insert into owner_entry values (?,?,?,?)',('entry','de','Justiz',json.dumps(x)));c.executemany('insert into decision values (?,?,?,?)',[(d['id'],'entry',d['family_id'],json.dumps(d)) for d in x['decisions']]);c.execute('insert into supersedes values (?)',('old1',));c.commit();c.close();d=connect(old,ov,False);all=lookup(d,'de','Justiz');self.assertEqual({r['id'] for r in all if r['source']=='immutable_catalog'},{'old2','old3'});self.assertEqual(lookup(d,'de','Justiz','just')[0]['eligibility'],'eligible');self.assertEqual({r['eligibility'] for r in lookup(d,'de','Justiz','jur')},{'eligible','excluded'});self.assertFalse(lookup(d,'en','Justiz'));d.close()
if __name__=='__main__':unittest.main()

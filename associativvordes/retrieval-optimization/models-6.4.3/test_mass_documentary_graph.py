import base64, hashlib, json, unittest
from batch_documentary_graph import article, donor, PINS
from reviewed_parent_rules import DIRECT_RULES, PARENT_RULES

class ExactSourceGraphTests(unittest.TestCase):
    def record(self):
        raw=json.dumps({'lang_code':'es','word':'prueba','pos':'noun','senses':[{'glosses':['ensayo']},{'glosses':['examen'],'form_of':[{'word':'probar'}]}]}).encode()
        return dict(edition='es',source_sha256=PINS['es'],line=1,raw_sha256=hashlib.sha256(raw).hexdigest(),language='es',word='prueba',raw_base64=base64.b64encode(raw).decode())
    def test_exact_source_slots(self):
        self.assertEqual(article(self.record())['slots'],[{'slot':0,'glosses':['ensayo'],'form_of':False},{'slot':1,'glosses':['examen'],'form_of':True}])
    def test_source_hash_mismatch(self):
        with self.assertRaises(ValueError): article(dict(self.record(),raw_sha256='0'*64))
    def test_source_edition_mismatch(self):
        with self.assertRaises(ValueError): article(dict(self.record(),source_sha256=PINS['fr']))
    def test_source_word_mismatch(self):
        with self.assertRaises(AssertionError): article(dict(self.record(),word='otro'))
    def test_donor_uncertainty(self):
        self.assertIsNone(donor({'language':'es','text':['possibly from Latin'], 'templates':[], 'links':[]},str.lower))
    def test_reviewed_rules_scoped(self):
        for (f,p,w,s),(kind,s2) in DIRECT_RULES.items():
            self.assertTrue(all((f,p,w,kind))); self.assertNotEqual(p,w); self.assertEqual(s,s2); self.assertTrue(s.startswith('-')); self.assertNotIn(s,('-a','-o','-s','-es','-ar','-er','-ir'))
        for f,l,w,m,c,r in PARENT_RULES.values():
            self.assertTrue(all((f,l,w,m,c,r))); self.assertIn(l,PINS)
if __name__=='__main__':unittest.main()

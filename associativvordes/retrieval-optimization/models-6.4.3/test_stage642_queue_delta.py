import collections, pathlib, tempfile, shutil, unittest
from apply_stage642_memberships import packet
from apply_stage642_queue_delta import load_review,REVIEW
HERE=pathlib.Path(__file__).parent
class QueueReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,_,_,_,cls.q,_,_=packet(HERE);cls.r,cls.rows=load_review(HERE,cls.q)
    def test_exact_coverage(self):
        self.assertEqual(len(self.rows),247)
        self.assertEqual(len({x['archived_scope'] for x in self.rows}),247)
        self.assertEqual(collections.Counter(x['verdict'] for x in self.rows),{'admit':243,'hold':4})
    def test_held_scopes(self):
        self.assertEqual({x['archived_scope'] for x in self.rows if x['verdict']=='hold'},{'et11:membership:'+n for n in ('12901','12902','13033','13161')})
    def test_identity_change_rejected(self):
        q=[dict(x) for x in self.q];next(x for x in q if x['status']=='pending_current_admissibility')['sense']='changed'
        with self.assertRaisesRegex(ValueError,'identity drift'):load_review(HERE,q)
    def test_missing_scope_rejected(self):
        q=[x for x in self.q if x['archived_scope']!=self.rows[0]['archived_scope']]
        with self.assertRaisesRegex(ValueError,'incomplete'):load_review(HERE,q)
    def test_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)
            for name in ('stage642-queue-review-receipt.json','stage642-development-membership-queue.jsonl.gz','stage642-queue-editorial-review.tsv','stage642-queue-supplemental-sources.json',REVIEW):shutil.copyfile(HERE/name,p/name)
            with open(p/REVIEW,'ab') as f:f.write(b'tamper')
            with self.assertRaisesRegex(ValueError,'pin mismatch'):load_review(p,self.q)
    def test_no_extra_authority(self):
        for x in self.rows:
            self.assertFalse(x['production']);self.assertEqual(x['frequency_state'],'unassessed');self.assertEqual(x['model_state'],'unassessed')
        self.assertFalse(self.r['protected_labels_accessed'])
if __name__=='__main__':unittest.main()

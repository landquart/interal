import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from review_batch_stage642 import build

HERE=Path(__file__).parent

class EvidenceBatch(unittest.TestCase):
    def setUp(self):
        self.rows={r["id"].rsplit(":",1)[1]:r for r in map(json.loads,gzip.open(HERE/"first-batch-evidence-45.jsonl.gz"))}
    def test_receipt(self):
        r=json.loads((HERE/"first-batch-evidence-receipt.json").read_text())
        self.assertEqual(len(self.rows),45)
        self.assertEqual(r["decision_counts"],{"confirmed":40,"insufficient_evidence":5})
        self.assertEqual(sha256(gzip.decompress((HERE/"first-batch-evidence-45.jsonl.gz").read_bytes())).hexdigest(),r["output_uncompressed_sha256"])
    def test_authority_does_not_transfer(self):
        self.assertEqual(self.rows["13037"]["owner_annotation"]["outcome"],"not_accepted_condition_not_verified")
        self.assertEqual(self.rows["13037"]["evidence_status"],"insufficient_evidence")
        self.assertEqual(self.rows["13161"]["owner_annotation"]["outcome"],"owner_accepted_not_independently_verified")
        self.assertEqual(self.rows["13161"]["evidence_status"],"insufficient_evidence")
        self.assertNotIn("12948",self.rows) # earlier exact owner rejection was carried, not reopened
    def test_frequency_and_models_unchanged(self):
        self.assertEqual({k for k,v in self.rows.items() if v["frequency_state"]=="frequency_hold"},{"1245","12936","12998","13103"})
        self.assertEqual(self.rows["1245"]["family"],"et11:family:fac")
        self.assertTrue(self.rows["1245"]["archival_family_was_unassigned"])
        self.assertTrue(all(not r[k] for r in self.rows.values() for k in ("published_membership_changed","model_or_representative_changed","sense_ipm_inferred")))
if __name__=="__main__":
    unittest.main()

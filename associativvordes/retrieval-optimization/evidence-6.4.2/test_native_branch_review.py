import gzip
from hashlib import sha256
import json
from pathlib import Path
import unittest

HERE=Path(__file__).parent

class BranchWitnesses(unittest.TestCase):
    def setUp(self):
        blob=gzip.decompress((HERE/"native-confirmed-branch-readings.jsonl.gz").read_bytes())
        self.rows=list(map(json.loads,blob.splitlines()))
        self.receipt=json.loads((HERE/"native-confirmed-branch-receipt.json").read_text())
        self.assertEqual(sha256(blob).hexdigest(),self.receipt["output_uncompressed_sha256"])
    def test_scoped_census(self):
        k={(x["family"],x["language"],x["word"],x["source_reading"]["line"],x["source_reading"]["slot"]) for x in self.rows}
        self.assertEqual(len(k),45)
        self.assertEqual(len({x[:3] for x in k}),43)
        self.assertEqual(self.receipt["branches"],14)
    def test_not_wordwide(self):
        self.assertEqual([x["source_reading"]["slot"] for x in self.rows if x["word"]=="manosear"],[0])
        self.assertEqual([x["source_reading"]["slot"] for x in self.rows if x["word"]=="Kontaktabbruch"],[0])
        self.assertEqual([x["source_reading"]["slot"] for x in self.rows if x["word"]=="manotada"],[0,1])
        self.assertTrue(all(x["word"] not in {"manecilla","Alma","Höllentempo","Temposchwelle"} for x in self.rows))
    def test_evidence_separation(self):
        for x in self.rows:
            self.assertTrue(x["approved_anchor"]["source_refs"])
            self.assertEqual(x["source_reading"]["raw_sha256"],x["exact_route_witness"]["raw_sha256"])
            self.assertTrue(x["historical_lexicon"])
            self.assertFalse(x["stable_registry_id_assigned"])
            self.assertFalse(x["published_membership_changed"])
            self.assertEqual(x["frequency_status"],"not_changed_or_assigned")
if __name__=="__main__":
    unittest.main()

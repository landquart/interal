from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from load_stage643_reviewed_model_batches import load_model_batches

class ReviewedModelBatchesTest(unittest.TestCase):
    def test_no_packet_leaves_registry_default_unchanged(self):
        self.assertEqual(load_model_batches([],None,None,None,None,None),{})
    def test_require_exact_archive(self):
        with self.assertRaisesRegex(ValueError,"locked development archive"):
            load_model_batches([Path("anything")],None,None,{},[],None)
    def test_fail_closed_on_unpinned_packet_before_sql(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"shape.json";p.write_text('{"records":[]}')
            with self.assertRaisesRegex(ValueError,"not checksum-approved"):
                load_model_batches([p],object(),None,{},[],Path(__file__).parent)

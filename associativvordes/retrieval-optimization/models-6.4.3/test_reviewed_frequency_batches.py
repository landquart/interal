import copy,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from load_stage643_reviewed_frequency_batches import load_frequency_batches

class ReviewedFrequencyBatchTests(unittest.TestCase):
    def setUp(self):
        self.packet=Path(__file__).with_name("stage643-short-latin-corpes-floors.json")
        self.bindings={q["scope"]:{**q,"documented_model":q["model"],"documented_first_component":q["first_component"],
            "spelling_upper_F":q["F"][1],"development_only":True} for q in json.loads(self.packet.read_text())["rows"]}
    def test_exact_floors(self):
        self.assertEqual(self.bindings.keys(),load_frequency_batches([self.packet],self.bindings,set()).keys())
    def test_prior_frequency_untouched(self):
        with self.assertRaisesRegex(ValueError,"already bound"):
            load_frequency_batches([self.packet],self.bindings,{next(iter(self.bindings))})
    def test_homographic_sense_mismatch_aborts(self):
        c=copy.deepcopy(self.bindings);c[next(iter(c))]["sense"]="unrelated"
        with self.assertRaisesRegex(ValueError,"identity drift"):
            load_frequency_batches([self.packet],c,set())
    def test_no_model_packet_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"require validated development model packets"):
            load_frequency_batches([self.packet],{},set())
    def test_no_unpinned_frequency(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"packet.json";p.write_bytes(self.packet.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"not checksum-approved"):
                load_frequency_batches([p],self.bindings,set())

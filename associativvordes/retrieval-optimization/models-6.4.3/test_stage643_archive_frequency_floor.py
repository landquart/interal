"""Guard the narrow, opt-in lane for existing documentary bindings."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from load_stage643_archive_frequency_floor import load, LOCK

PATH = Path(__file__).with_name("stage643-archive-frequency-wave08.json")

class ArchivedFrequencyScopeTests(unittest.TestCase):
    def test_tampered_packet_fails_before_scope_inspection(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"packet.json"
            p.write_bytes(PATH.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"not checksum-approved"):
                load(p,object(),{},set(),set(),set())

    def test_no_database_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"no base"):
            load(PATH,None,{},set(),set(),set())

    def test_unscoped_or_already_allocated_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"not an unmeasured"):
            load(PATH,object(),{},set(),set(),set())
        first = next(iter(LOCK))
        with self.assertRaisesRegex(ValueError,"sid in bound=True"):
            load(PATH,object(),{first:{}},{first},{first},set())

    def test_model_drift_cannot_transfer_interval(self):
        first = next(iter(LOCK))
        row={k:"wrong" for k in ("family","lexeme","sense","language","word")}
        with self.assertRaisesRegex(ValueError,"identity drift"):
            load(PATH,object(),{first:row},{first},set(),set())

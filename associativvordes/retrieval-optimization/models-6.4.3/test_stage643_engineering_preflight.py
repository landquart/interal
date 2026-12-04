import gzip, hashlib, tempfile, unittest
from pathlib import Path
from verify_stage643_engineering_preflight import check, intervals_ok, read_locked, verified_file

class EngineeringPreflightTests(unittest.TestCase):
    def test_strict_positive_f(self):
        for v in ([0,40],[-1,0],[4,2],[True,100],[4,float('inf')],[1,101], None):
            self.assertFalse(intervals_ok(v),v)
        self.assertTrue(intervals_ok([4,100]))
        self.assertTrue(intervals_ok([20,20]))
    def test_wrong_digest_aborts_before_parsing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.gz'
            p.write_bytes(gzip.compress(b'not JSON label data',mtime=0))
            with self.assertRaisesRegex(ValueError,'does not match frozen checkpoint'):
                read_locked(p,'0'*64)
    def test_gate_provenance_via_literal_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.json';p.write_bytes(b'{}')
            verified_file(p,hashlib.sha256(b'{}').hexdigest(),'metadata')
            with self.assertRaisesRegex(ValueError,'metadata SHA mismatch'):
                verified_file(p,'0'*64,'metadata')
    def test_nonhex_lock_rejected(self):
        with self.assertRaisesRegex(ValueError,'Invalid SHA lock'):
            read_locked(Path('not-opened'),'g'*64)

if __name__=='__main__': unittest.main()

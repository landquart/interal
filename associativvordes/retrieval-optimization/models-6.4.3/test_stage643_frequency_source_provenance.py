"""Ensure frequency source labels come from validated packets and never change scores."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from load_stage643_reviewed_frequency_batches import load_frequency_batches,APPROVED
from verify_stage643_frequency_provenance_delta import verify,parse_lanes,BLOCKERS,REGISTRY
from apply_stage643_directed_formation_delta import REVIEWED_FREQUENCY_EVIDENCE

ROOT=Path(__file__).parent

class FrequencySourceProvenanceTest(unittest.TestCase):
    def test_all_approved_lanes_have_unambiguous_metadata(self):
        names=set(REVIEWED_FREQUENCY_EVIDENCE.values())
        self.assertEqual(len(names),len(REVIEWED_FREQUENCY_EVIDENCE))
        self.assertEqual({a[0] for a in APPROVED.values()},REVIEWED_FREQUENCY_EVIDENCE.keys())

    def test_lane_sink_is_optional_and_only_from_checksum_approved_packet(self):
        p=ROOT/"stage643-parvenu-bnc-floor.json"
        q,=json.loads(p.read_bytes())["rows"]
        m={**q,"documented_model":q["model"],"documented_first_component":q["first_component"],
           "spelling_upper_F":q["F"][1],"development_only":True}
        binds={q["scope"]:m}
        sink={}
        self.assertEqual(load_frequency_batches([p],binds,set(),provenance_by_scope=sink),
                         load_frequency_batches([p],binds,set()))
        self.assertEqual(sink,{q["scope"]:"bnc_literal"})
        sink={}
        with self.assertRaises(ValueError):
            load_frequency_batches([p,p],binds,set(),provenance_by_scope=sink)
        self.assertEqual(sink,{})
        with TemporaryDirectory() as d:
            other=Path(d)/"corpes-whatever.json"
            other.write_bytes(p.read_bytes())
            self.assertEqual(parse_lanes(Path(d),[other.name]),{q["scope"]:"bnc_literal"})
            other.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"digest not approved"):
                parse_lanes(Path(d),[other.name])

    def test_audit_distinguishes_renaming_from_score_drift(self):
        with TemporaryDirectory() as d:
            left,right=Path(d)/"left",Path(d)/"right"
            left.mkdir();right.mkdir()
            rows=[dict(model="approved",working_representative=dict(scope="s",F=[1,10]),
                       frequency_evidence="archived_corpes_pos_lexical_floor"),
                  dict(model="without",working_representative=None)]
            def write(root,data):
                b=b"\n".join(json.dumps(row).encode() for row in data)
                (root/BLOCKERS).write_bytes(gzip.compress(b"dummy strict identical source"))
                (root/REGISTRY).write_bytes(gzip.compress(b))
                (root/"receipt.json").write_text(json.dumps({"working-model-registry_sha256":sha256(b).hexdigest(),"working":1}))
            write(left,rows)
            changed=deepcopy(rows)
            changed[0]["frequency_evidence"]=REVIEWED_FREQUENCY_EVIDENCE["dlex_literal"]
            write(right,changed)
            self.assertEqual(verify(left,right,{"s":"dlex_literal"})["corrected_registry_rows"],1)
            changed[0]["working_representative"]["F"][0]=2
            write(right,changed)
            with self.assertRaisesRegex(ValueError,"non-provenance drift"):
                verify(left,right,{"s":"dlex_literal"})

if __name__=="__main__":unittest.main()

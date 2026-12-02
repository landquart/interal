import unittest
from lewis_short_fullform import scan
from romance_native_overlay import attach_romance, FIELD
from romance_native_routes import links

class NativeSources(unittest.TestCase):
    def test_precise_operand(self):
        self.assertEqual(list(links("es","contenedor",["De contener y el sufijo -dor."],
              [["contener","contener#Español"],["-dor","-dor#Español"]]))[0][:2],
              ("affix",("es","contener")))
        self.assertEqual(list(links("it","foo",["dal latino corpŏrĕus, ossia foobar"],
              [["corpŏrĕus","corporeus#Latino"]]))[0][:2],("historical",("la","corporeus")))
    def test_lookalikes_and_ambiguous_fields_fail_closed(self):
        self.assertEqual(list(links("es","foo",["Del castellano antiguo bar, del latín corpus."],
            [["corpus","corpus#Latín"]])),[])
        self.assertEqual(list(links("fr","foo",["Du latin corpus.", "Du grec ancien λόγος."],
            [["corpus","corpus#la"]])),[])
        self.assertEqual(list(links("fr","foo",["Du latin corpus."],[["corpus","corpus#fr"]])),[])
        self.assertEqual(list(links("es","foo",["De barrer y el sufijo -ito."],[["barrer","barrero#Español"]])),[])
    def test_lewis_header_and_homonym_id(self):
        xml='''<entryFree id="n1"><orth lang="la" extent="full">corpŏrĕus</orth><etym>corpus</etym></entryFree>
          <entryFree id="n2"><orth lang="la" extent="full">corpus</orth><sense><etym>cortex</etym></sense></entryFree>
          <entryFree id="n3"><orth lang="la" extent="full">corpus</orth></entryFree>'''.encode()
        heads,edges,n=scan(xml)
        self.assertEqual(n,3)
        self.assertEqual(len(heads["la","corpus"]),2)
        self.assertEqual(edges["la","corporeus"][b"n1"][0],("la","corpus"))
        self.assertNotIn(("la","corpus"),edges)
    def test_known_exclusions_are_not_exposed(self):
        k=("et11:element:loc","es","locativo"); c={k:[{"status":"candidate_only"}]}
        for key,status in (("owner_scope_decisions","excluded"),("reconciled_archival_scopes","later_exclusion")):
            before={key:[{"status":status}]}
            self.assertEqual(attach_romance(before,c,*k),{**before,FIELD:[]})
        self.assertEqual(attach_romance({},c,*k),{FIELD:c[k]})
    def test_committed_overlay_and_handoff(self):
        import gzip,json
        from hashlib import sha256
        from pathlib import Path
        from romance_native_overlay import load_romance
        p=Path(__file__).parent
        overlay=load_romance(p/"romance-native-results")
        self.assertIn(("et11:element:ten","es","contenedor"),overlay)
        self.assertIn(("et11:element:loc","es","locativo"),overlay)
        self.assertEqual(len(overlay),798)
        r=json.loads((p/"final-development-receipt.json").read_text())
        data=gzip.decompress((p/"final-development-800.jsonl.gz").read_bytes())
        self.assertEqual(sha256(data).hexdigest(),r["final_registry_uncompressed_sha256"])
        self.assertEqual(len(data.splitlines()),800)
        self.assertEqual(r["totals"]["final_hits"],6597)

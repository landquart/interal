import unittest
from pathlib import Path
from collections import defaultdict
from verify_independent_editorial_formation_delta import load_packet,bind_into_assembly

class EditorialDeltaTest(unittest.TestCase):
    def test_exact_packet_and_group_cohesion(self):
        rows,r=load_packet(Path(__file__).parent)
        self.assertEqual((r["exact_editorial_formations"],r["fully_documented_pending_archive_groups"]),(52,25))
        self.assertEqual(len({x["stable_model"] for x in rows}),32)
        by_id={x["archive_id"]:x for x in rows}
        for a,b in [(11223,11224),(12739,12745),(529,530),(11253,11256),(5627,5628),(5627,5633),(5638,5639),(5638,5654),(2883,2884),(2883,2888),(12205,12213)]:
            x,y=(by_id[f"et11:membership:{i}"] for i in (a,b))
            self.assertEqual(x["stable_model"],y["stable_model"])
            self.assertEqual(x["first_component"],y["first_component"])
        self.assertFalse(r["production_changed"])
        self.assertEqual(r["frequency_transfers"],0)
        self.assertEqual(r["final_representatives"],0)
    def test_binding_fails_closed(self):
        w=Path(__file__).parent
        rows,_=load_packet(w)
        archive={q["archive_id"]:{**q,"role":"member","gloss":q["archive_gloss"],"old_status":"derivative_working_only"} for q in rows}
        ids=set(archive)
        confirmed={tuple(q[k] for k in ("family","language","word","lexeme","sense")) for q in rows}
        f=defaultdict(list)
        bind_into_assembly(w,archive,ids,confirmed,set(),{},f)
        self.assertEqual(len(f),52)
        with self.assertRaises(ValueError):
            bind_into_assembly(w,archive,ids,set(),set(),{},defaultdict(list))
        with self.assertRaises(ValueError):
            bind_into_assembly(w,archive,ids,confirmed,set(),{rows[0]["archive_id"]:{"decision":"owner_excluded"}},defaultdict(list))
        with self.assertRaises(ValueError):
            bind_into_assembly(w,archive,ids-{rows[0]["archive_id"]},confirmed,set(),{},defaultdict(list))

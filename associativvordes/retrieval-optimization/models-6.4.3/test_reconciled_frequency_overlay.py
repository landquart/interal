"""Protect historical development frequency replay against cross-scope allocation."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from load_stage643_reconciled_frequency import SCOPES, load_lexical_frequencies

class LexicalOverlayTest(unittest.TestCase):
    def setUp(self):
        self.packet=Path(__file__).with_name("stage643-reconciled-russian-frequency.json")
        self.bindings={}
        for q in json.loads(self.packet.read_text())["records"]:
            self.bindings[q["scope"]]={**q,"development_only":True,
                "documented_model":q["model"],"documented_first_component":q["first_component"],
                "spelling_upper_F":q["F"][1]}
    def test_exact_identity_replay(self):
        self.assertEqual(load_lexical_frequencies(self.packet,self.bindings,set()).keys(),SCOPES)
    def test_hold_prior_frequency(self):
        with self.assertRaisesRegex(ValueError,"outside new development"):
            load_lexical_frequencies(self.packet,self.bindings,{next(iter(SCOPES))})
    def test_hold_other_reading(self):
        b=copy.deepcopy(self.bindings)
        b[next(iter(SCOPES))]["sense"]="unrelated homographic meaning"
        with self.assertRaisesRegex(ValueError,"identity drift"):
            load_lexical_frequencies(self.packet,b,set())
    def test_hold_when_missing_overlay(self):
        with self.assertRaisesRegex(ValueError,"require the validated development overlay"):
            load_lexical_frequencies(self.packet,{},set())
    def test_hold_unpinned_corpus_packet(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"packet.json"
            p.write_bytes(self.packet.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"digest changed"):
                load_lexical_frequencies(p,self.bindings,set())

class EnglishItalianOverlayTest(unittest.TestCase):
    def setUp(self):
        from load_stage643_reconciled_frequency import EN_IT_SCOPES, load_en_it_floors
        self.scopes,self.load=EN_IT_SCOPES,load_en_it_floors
        self.packet=Path(__file__).with_name("stage643-reconciled-en-it-floors.json")
        self.bindings={}
        for q in json.loads(self.packet.read_text())["rows"]:
            self.bindings[q["scope"]]={**q,"development_only":True,
                "documented_model":q["model"],"documented_first_component":q["first_component"],
                "spelling_upper_F":q["F"][1]}
    def test_exact_identity_replay(self):
        self.assertEqual(self.load(self.packet,self.bindings,set()).keys(),self.scopes)
    def test_hold_prior_frequency(self):
        with self.assertRaisesRegex(ValueError,"outside new development"):
            self.load(self.packet,self.bindings,{next(iter(self.scopes))})
    def test_hold_other_word_or_cap(self):
        b=copy.deepcopy(self.bindings)
        b[next(iter(self.scopes))]["word"]="different"
        with self.assertRaisesRegex(ValueError,"identity drift"):
            self.load(self.packet,b,set())
        b=copy.deepcopy(self.bindings)
        b[next(iter(self.scopes))]["spelling_upper_F"]=1
        with self.assertRaisesRegex(ValueError,"incompatible"):
            self.load(self.packet,b,set())
    def test_hold_when_missing_overlay(self):
        with self.assertRaisesRegex(ValueError,"require the validated"):
            self.load(self.packet,{},set())
    def test_hold_unpinned_corpus_packet(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"packet.json"
            p.write_bytes(self.packet.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"digest changed"):
                self.load(p,self.bindings,set())

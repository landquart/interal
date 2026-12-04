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

    def test_multiple_independently_pinned_corpus_lanes(self):
        extra=[self.packet.with_name(n) for n in ("stage643-admirador-pos-floor.json","stage643-short-latin-en-it-floors.json","stage643-latin04-corpes-floors.json","stage643-altercation-floor.json","stage643-sensoriel-lexique-floor.json","stage643-parvenu-bnc-floor.json","stage643-context-guarded-bnc-floors.json")]
        bindings=copy.deepcopy(self.bindings)
        for p in extra:
            for q in json.loads(p.read_text())["rows"]:
                bindings[q["scope"]]={**q,"documented_model":q["model"],"documented_first_component":q["first_component"],
                    "spelling_upper_F":q["F"][1],"development_only":True}
        self.assertEqual(len(bindings),16)
        out=load_frequency_batches([self.packet,*extra],bindings,set())
        self.assertEqual(out.keys(),bindings.keys())
        self.assertEqual(out,load_frequency_batches([*extra,self.packet],bindings,set()))
        with self.assertRaisesRegex(ValueError,"already bound"):
            load_frequency_batches([self.packet,*extra,extra[0]],bindings,set())

    def test_provenance_guards_refuse_other_part_of_speech_or_source(self):
        from load_stage643_reviewed_frequency_batches import provenance
        en=json.loads(self.packet.with_name("stage643-short-latin-en-it-floors.json").read_text())["rows"][0]
        with self.assertRaisesRegex(ValueError,"lexical unigram provenance drift"):
            provenance(en,"unigram","verb")
        with self.assertRaisesRegex(ValueError,"lexical unigram provenance drift"):
            provenance({**en,"source_sha256":"invalid"},"unigram","noun")

    def test_spanish_verb_requires_original_V_lane(self):
        from load_stage643_reviewed_frequency_batches import provenance
        packet=self.packet.with_name("stage643-latin04-corpes-floors.json")
        q=next(r for r in json.loads(packet.read_text())["rows"] if r["word"]=="satisfacer")
        self.assertEqual(provenance(q,"corpes","verb")[0],29.482670)
        q["original_loci"]=[[a,"A",c,d,e] for a,_,c,d,e in q["original_loci"]]
        with self.assertRaisesRegex(ValueError,"POS provenance not present"):
            provenance(q,"corpes","verb")

    def test_lexique_must_bind_the_original_pos(self):
        from load_stage643_reviewed_frequency_batches import provenance
        row=json.loads(self.packet.with_name("stage643-sensoriel-lexique-floor.json").read_text())["rows"][0]
        self.assertEqual(provenance(row,"lexique","adj"),(0.54,1/3))
        row["original_loci"]=[[119639,"NOM","0.54"]]
        with self.assertRaisesRegex(ValueError,"Lexique original POS drift"):
            provenance(row,"lexique","adj")

    def test_bnc_rejects_mixing_separately_published_wordforms(self):
        from load_stage643_reviewed_frequency_batches import provenance
        row=json.loads(self.packet.with_name("stage643-parvenu-bnc-floor.json").read_text())["rows"][0]
        self.assertEqual(provenance(row,"bnc_literal","noun"),(0.114827,1/3))
        row["original_loci"][0][3]="parvenus"
        with self.assertRaisesRegex(ValueError,"BNC literal token or tag drift"):
            provenance(row,"bnc_literal","noun")

    def test_bnc_context_rejects_repeated_token_and_rounding_up(self):
        from load_stage643_reviewed_frequency_batches import provenance
        row=json.loads(self.packet.with_name("stage643-context-guarded-bnc-floors.json").read_text())["rows"][0]
        self.assertEqual(provenance(row,"bnc_context","noun"),(0.031316,1/3))
        q={**row,"typed_corpus_ipm":"0.031317"}
        with self.assertRaisesRegex(ValueError,"BNC context evidence drift"):
            provenance(q,"bnc_context","noun")
        q={**row,"original_loci":[row["original_loci"][0]]*3}
        with self.assertRaisesRegex(ValueError,"BNC context evidence drift"):
            provenance(q,"bnc_context","noun")

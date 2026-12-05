"""Guard the opt-in national continuation without inferring frequencies."""
import base64,gzip,json,hashlib,unittest
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
W=Path(__file__).parent
H=lambda x:hashlib.sha256(x).hexdigest()
PINS={1:('68e0ac84f8f7a3fcc50038bf48bca529b29808a7616edd2377676d6e0aa6678b',62),2:('051c64557d8d508509ad8e221c6064a8e86f2f7b60ecfd1960b0913f313d1bea',189),3:('93dff061241359a01ffad53ad6ea96b199e26aba9c55171b81bc9294e887118b',67),4:('afbac37457db432af556c74e8de5048047043c62797deb701c477fd25c434dd9',84),5:('8a862f38f5e5755cc0a01b4a110e4b264f0549484aee76a9f332573ebb0ff98f',24),6:('38f98b449bddb7d2eb8f3fbb87b4c3dd611b3ae8d82a78b708ab5f10859cab0c',28),7:('ad88a10eab7a2d566c229c7cea244f9d302e6921ef9151c80b0e6487b4ed53ab',11),8:('58fdc95a61407b5e864913b0c8d3a0c2b1ebcbfed4c803177af99d42d732473e',33),9:('e5529dc62104d1e355bb58885a40ad372de63ef15c914d265c79e84a4fb01015',16),10:('0b7a693c444f14da9166ad21ecfcf3e5f6fb89abe1eeed0c8b3e9d5583ce0bfb',22),11:('0d7720971536361050f0af5da01efec9b05c7b4c8ff584b8f1e05e6312ff9620',20),12:('e360c8f69102b95f3740ccef3f6cedfdba535f7e7974146ff5728a7b08eaf2a3',54),13:('954dd0ccee6330d1ad7a9d2770f1074b764729fa06a82a86a94ff485cc7f94cb',18),14:('3573087d034fc8ef79e1088f9cf57ab48c9c226d542dc63e3608c5184b055775',11),15:('88c209a1795d31aff4315ecd1a229bcfcfb951e1b8f7704729187b9752648099',29),16:('3706e557fa5d0f8fa3985c091c0f77b02d639838581ee5cef791f855a8e4e12f',20),17:('a0f4e2690cf7e283f9f3908061fee7b31eccdd60d45d1c11b07a9c1ce2f56be0',15)}
PINS[18] = ('98f3d702480f1cb467f62d5c1cd4e8f2dc1446f37d1ef56404890344cd9e7951', 37)

ARCHIVE_SHA256 = '8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
PINS[19] = ('019dafbe75efc8887c9f2d29637662aa649d5e10dd99c5c86cb63bb9e6184e79', 251)

PINS[20] = ('82282eb177bd7a451587bd4ab7676a896e797f496420d85545f1329b65185bd3', 25)

def read(n):
    raw=gzip.decompress(base64.b64decode((W/f'stage643-national-ende-ru-round{n}-models.json.gz.b64.txt').read_text()))
    return raw,json.loads(raw)
class NationalContinuation(unittest.TestCase):
    def test_exact_pins(self):
        prior=set()
        for pin,ids in APPROVED.items():
            if pin not in {p for p,n in PINS.values()}:prior.update(ids)
        used=set()
        for n,(pin,count) in PINS.items():
            raw,p=read(n)
            self.assertEqual(H(raw),pin)
            ids={r['scope'] for r in p['records']}
            self.assertEqual(len(ids),count)
            self.assertEqual(p['bindings'],count)
            self.assertEqual(ids,APPROVED[pin])
            self.assertFalse(ids&(used|prior))
            used.update(ids)
        self.assertEqual(len(used),1016)
    def test_original_residual_partition(self):
        rows=list(map(json.loads,gzip.open(W/'stage643-national-ende-ru-remaining-model-scopes.jsonl.gz','rt')))
        ids={r['scope']:r for r in rows}
        self.assertEqual(len(ids),1079)
        used=set()
        for n in PINS:
            for r in read(n)[1]['records']:
                q=ids[r['scope']]
                for k in ('scope','sense','lexeme','family','language','word'):
                    self.assertEqual(r[k],q[k])
                # Upstream remaining-scope schema does not necessarily retain the full
                # archival gloss and role. Those were checked against the locked SQLite.
                for k in ('gloss','role','old_model'):
                    if k in q:self.assertEqual(r[k],q[k])
                used.add(r['scope'])
        self.assertEqual(len(set(ids)-used),63)
    def test_guards(self):
        ex=set()
        for name in ('owner-exact-model-decisions-20261203-exclusions.jsonl.gz','owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz'):
            for r in map(json.loads,gzip.open(W/name,'rt')):ex.add((r['language'],r['word'].casefold()))
        for n in PINS:
            p=read(n)[1]
            for k in ('membership_changed','frequency_changed','production_changed','applied_to_experimental_registry','global_representative_certified'):self.assertIs(p[k],False)
            for r in p['records']:
                self.assertIsNone(r['frequency_F'])
                self.assertIs(r['development_only'],True)
                self.assertEqual(r['authority'],'exact_confirmed_archive_scope')
                self.assertEqual(r['base_status'],'derivative_working_only')
                self.assertNotEqual(r['role'],'base')
                self.assertNotIn((r['language'],r['word'].casefold()),ex)
                self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'))
                self.assertTrue(r['documented_first_component'])
                self.assertEqual(r['for_streams'],[5,6])
                if n in {19, 20}:
                    evidence = r['source']['archive_pinned_source']
                    self.assertTrue(evidence['archive_chain_reviewed'])
                    self.assertEqual(evidence['artifact_id'], 15334035661)
                    self.assertEqual(evidence['artifact_sha256'], ARCHIVE_SHA256)
                    self.assertEqual(evidence['exact_reading'], r['gloss'])
                    self.assertRegex(evidence['raw_sha256'], r'^[0-9a-f]{64}$')
                    self.assertTrue(evidence['archive_formal_chain'])
                    self.assertTrue(r['reviewed_chain'])
                else:
                    self.assertTrue(r['source']['literal_or_reviewed_sense_slots'])
                    self.assertEqual(r['source']['dictionary']['word'],r['word'])
    def test_round18_published_handoff_partition(self):
        prefix = 'stage643-national-round18-'
        receipt = json.loads((W / f'{prefix}integrated-receipt.json').read_text())
        datasets = {}
        for label, stamp in receipt['outputs'].items():
            compressed = base64.b64decode((W / f'{prefix}{label}.jsonl.gz.b64.txt').read_text())
            raw = gzip.decompress(compressed)
            self.assertEqual(H(compressed), stamp['sha256'])
            self.assertEqual(H(raw), stamp['uncompressed_sha256'])
            rows = list(map(json.loads, raw.splitlines()))
            key = 'id' if label == 'stage642-incremental-intake' else 'scope'
            datasets[label] = {r[key]: r for r in rows}
            self.assertEqual(len(datasets[label]), stamp['count'])
            self.assertEqual(len(rows), stamp['count'])
        handoff = datasets['streams5-6-integrated-handoff']
        remaining = datasets['remaining-scopes']
        original = {r['scope'] for r in map(json.loads, gzip.open(
            W / 'stage643-national-ende-ru-remaining-model-scopes.jsonl.gz', 'rt'))}
        self.assertEqual(handoff.keys() | remaining.keys(), original)
        self.assertFalse(handoff.keys() & remaining.keys())
        self.assertEqual(remaining.keys(), datasets['residual-source-census'].keys())
        self.assertTrue(receipt['replay_after']['german_original_source_replayed'])
        for record in read(18)[1]['records']:
            assigned = handoff[record['scope']]
            for field in ('word', 'lexeme', 'sense', 'family', 'language',
                          'documented_model', 'documented_first_component'):
                self.assertEqual(assigned[field], record[field])
            self.assertIn(record['scope'], assigned['current_retained_scopes'])
            self.assertEqual(assigned['for_streams'], [5, 6])
        intake = datasets['stage642-incremental-intake']
        other_pending = {uid for uid, row in intake.items() if row['review_lane']
                         == 'formation_pending_outside_replayed_national_archival_queue'}
        self.assertFalse(other_pending & original)
        self.assertEqual(len(other_pending), 771)

    def test_round19_exact_partitions_and_competitor_coverage(self):
        def read_outputs(prefix, receipt_name, primary_keys):
            receipt = json.loads((W / f'{prefix}-{receipt_name}.json').read_bytes())
            by_label = {}
            for label, stamp in receipt['outputs'].items():
                if label not in primary_keys:
                    continue
                packed = base64.b64decode((W / f'{prefix}-{label}.jsonl.gz.b64.txt').read_bytes())
                raw = gzip.decompress(packed)
                self.assertEqual(H(packed), stamp['sha256'])
                self.assertEqual(H(raw), stamp['uncompressed_sha256'])
                rows = list(map(json.loads, raw.splitlines()))
                by_label[label] = {q[primary_keys[label]]: q for q in rows}
                self.assertEqual(len(by_label[label]), len(rows))
                self.assertEqual(len(rows), stamp['count'])
            return receipt, by_label

        archive_key = {'remaining-scopes': 'scope'}
        old, archive_base = read_outputs('stage643-national-round18', 'integrated-receipt', archive_key)
        _, increment_base = read_outputs('stage643-stage642-incremental-formation', 'receipt',
                                        {'models': 'id', 'remaining': 'id'})
        receipt, latest = read_outputs('stage643-national-round19', 'integrated-receipt', {
            **archive_key, 'residual-source-census': 'scope', 'streams5-6-integrated-handoff': 'scope',
            'stage642-models': 'id', 'stage642-remaining': 'id',
            'stage642-streams5-6-competitors': 'documented_model',
        })
        archived = {r['scope']: r for r in read(19)[1]['records']}
        self.assertEqual(archive_base['remaining-scopes'].keys(),
                         archived.keys() | latest['remaining-scopes'].keys())
        self.assertFalse(archived.keys() & latest['remaining-scopes'].keys())
        self.assertEqual(latest['remaining-scopes'].keys(), latest['residual-source-census'].keys())
        self.assertEqual(receipt['replay_before'], old['replay_after'])
        self.assertTrue(receipt['replay_after']['german_original_source_replayed'])
        for uid, item in archived.items():
            handoff = latest['streams5-6-integrated-handoff'][uid]
            self.assertEqual(handoff['for_streams'], [5, 6])
            self.assertIn(uid, handoff['current_retained_scopes'])
            for k in ('lexeme', 'sense', 'family', 'documented_model', 'documented_first_component'):
                self.assertEqual(item[k], handoff[k])
        resolved, remaining = latest['stage642-models'], latest['stage642-remaining']
        self.assertEqual(resolved.keys() | remaining.keys(), increment_base['remaining'].keys())
        self.assertFalse(resolved.keys() & remaining.keys())
        self.assertFalse(resolved.keys() & increment_base['models'].keys())
        for uid, item in resolved.items():
            original = increment_base['remaining'][uid]
            for k in ('lexeme_id', 'lexical_head_id', 'sense_id', 'family', 'decision_id'):
                self.assertEqual(item[k], original[k])
            self.assertIsNone(item['frequency_F'])
            if 'source' in item:
                self.assertEqual(item['source']['artifact_sha256'], ARCHIVE_SHA256)
        all_incremental = increment_base['models'] | resolved
        candidate_ids = set()
        for model, report in latest['stage642-streams5-6-competitors'].items():
            self.assertEqual(report['for_streams'], [5, 6])
            for group in report['candidates']:
                for uid in group['membership_ids']:
                    self.assertNotIn(uid, candidate_ids)
                    candidate_ids.add(uid)
                    item = all_incremental[uid]
                    self.assertEqual(item['documented_model'], model)
                    self.assertEqual(item['lexeme_id'], group['lexeme_id'])
                    self.assertIn(item['sense_id'], group['sense_ids'])
        self.assertEqual(candidate_ids, all_incremental.keys())
        self.assertEqual(receipt['combined_remaining_by_language'], {'en': 66, 'de': 172, 'ru': 48})

    def test_round20_continuation_preserves_exact_identities(self):
        def read_outputs(round_n, labels):
            prefix = f'stage643-national-round{round_n}-'
            receipt = json.loads((W / f'{prefix}integrated-receipt.json').read_bytes())
            by_label = {}
            for label, key in labels.items():
                stamp = receipt['outputs'][label]
                packed = base64.b64decode((W / f'{prefix}{label}.jsonl.gz.b64.txt').read_bytes())
                raw = gzip.decompress(packed)
                self.assertEqual(H(packed), stamp['sha256'])
                self.assertEqual(H(raw), stamp['uncompressed_sha256'])
                rows = list(map(json.loads, raw.splitlines()))
                by_label[label] = {r[key]: r for r in rows}
                self.assertEqual(len(by_label[label]), len(rows))
                self.assertEqual(len(rows), stamp['count'])
            return receipt, by_label

        keys = {'remaining-scopes': 'scope', 'streams5-6-integrated-handoff': 'scope',
                'stage642-streams5-6-competitors': 'documented_model'}
        previous, before = read_outputs(19, keys)
        current, after = read_outputs(20, {**keys, 'residual-source-census': 'scope'})
        new = {r['scope']: r for r in read(20)[1]['records']}
        self.assertEqual(current['replay_before'], previous['replay_after'])
        self.assertEqual(before['remaining-scopes'].keys(),
                         after['remaining-scopes'].keys() | new.keys())
        self.assertFalse(after['remaining-scopes'].keys() & new.keys())
        self.assertEqual(after['remaining-scopes'].keys(), after['residual-source-census'].keys())
        self.assertEqual(after['streams5-6-integrated-handoff'].keys(),
                         before['streams5-6-integrated-handoff'].keys() | new.keys())
        for uid, item in new.items():
            handoff = after['streams5-6-integrated-handoff'][uid]
            self.assertIn(uid, handoff['current_retained_scopes'])
            for k in ('lexeme', 'sense', 'family', 'documented_model', 'documented_first_component'):
                self.assertEqual(item[k], handoff[k])
        transitions = before['stage642-streams5-6-competitors']
        self.assertEqual(transitions.keys(), after['stage642-streams5-6-competitors'].keys())
        for model, previous_handoff in transitions.items():
            current_handoff = after['stage642-streams5-6-competitors'][model]
            self.assertEqual(previous_handoff['candidates'], current_handoff['candidates'])
        for label, stamp in current['incremental_input_outputs'].items():
            for field, expectation in previous['outputs'][label].items():
                self.assertEqual(stamp[field], expectation)
        self.assertEqual(current['combined_remaining_by_language'], {'en': 57, 'de': 167, 'ru': 37})

    def test_round21_incremental_evidence_and_current_handoff(self):
        def read_outputs(stem, receipt_label, labels):
            receipt = json.loads((W / f'{stem}-{receipt_label}.json').read_bytes())
            by_label = {}
            for label, key in labels.items():
                stamp = receipt['outputs'][label]
                packed = base64.b64decode((W / f'{stem}-{label}.jsonl.gz.b64.txt').read_bytes())
                raw = gzip.decompress(packed)
                self.assertEqual(H(packed), stamp['sha256'])
                self.assertEqual(H(raw), stamp['uncompressed_sha256'])
                rows = list(map(json.loads, raw.splitlines()))
                by_label[label] = {r[key]: r for r in rows}
                self.assertEqual(len(by_label[label]), len(rows))
                self.assertEqual(len(rows), stamp['count'])
            return receipt, by_label

        prior, history = read_outputs('stage643-national-round19', 'integrated-receipt',
                                      {'stage642-models': 'id', 'stage642-remaining': 'id'})
        archive, _ = read_outputs('stage643-national-round20', 'integrated-receipt', {})
        _, earlier = read_outputs('stage643-stage642-incremental-formation', 'receipt', {'models': 'id'})
        receipt, latest = read_outputs('stage643-national-round21', 'integrated-receipt', {
            'stage642-models': 'id', 'stage642-remaining': 'id',
            'stage642-streams5-6-competitors': 'documented_model',
        })
        resolved, remaining = latest['stage642-models'], latest['stage642-remaining']
        self.assertEqual(resolved.keys() | remaining.keys(), history['stage642-remaining'].keys())
        self.assertFalse(resolved.keys() & remaining.keys())
        self.assertFalse(resolved.keys() & history['stage642-models'].keys())
        self.assertFalse(resolved.keys() & earlier['models'].keys())
        self.assertEqual(receipt['archival_replay'], archive['replay_after'])
        for uid, item in resolved.items():
            previous = history['stage642-remaining'][uid]
            for k in ('lexeme_id', 'lexical_head_id', 'sense_id', 'family', 'decision_id'):
                self.assertEqual(item[k], previous[k])
            self.assertIn(item['source_locus'], previous['source_loci'])
            self.assertTrue(set(item['evidence_ids']) <= set(previous['evidence_ids']))
            self.assertTrue(item['exact_source_reading'])
            self.assertTrue(item['source_formation'])
            self.assertIsNone(item['frequency_F'])
            if item['language'] == 'de':
                self.assertEqual(item['source_artifact'], 15495619991)
                self.assertEqual(item['source_sha256'], prior['german_original']['source_sha256'])
                self.assertEqual(item['source_locus'][1], item['source_sha256'])
            elif item['language'] == 'ru':
                self.assertTrue(item['source_url'].startswith('https://'))
                self.assertRegex(item['source_sense_sha256'], r'^[0-9a-f]{64}$')
        cumulative = (earlier['models'] | history['stage642-models']) | resolved
        seen = set()
        for model, report in latest['stage642-streams5-6-competitors'].items():
            self.assertEqual(report['for_streams'], [5, 6])
            for group in report['candidates']:
                for uid in group['membership_ids']:
                    self.assertNotIn(uid, seen)
                    seen.add(uid)
                    row = cumulative[uid]
                    self.assertEqual(row['documented_model'], model)
                    self.assertEqual(row['lexeme_id'], group['lexeme_id'])
                    self.assertIn(row['sense_id'], group['sense_ids'])
        self.assertEqual(seen, cumulative.keys())
        self.assertEqual(len(seen), receipt['cumulative_incremental_bindings'])
        self.assertEqual(receipt['combined_remaining_by_language'], {'en': 57, 'de': 137, 'ru': 25})

    def test_stage642_incremental_model_proofs_and_competition(self):
        prefix = 'stage643-stage642-incremental-formation'
        receipt = json.loads((W / f'{prefix}-receipt.json').read_text())
        datasets = {}
        for label, digest in receipt['outputs'].items():
            compressed = base64.b64decode((W / f'{prefix}-{label}.jsonl.gz.b64.txt').read_text())
            self.assertEqual(H(compressed), digest['sha256'])
            raw = gzip.decompress(compressed)
            self.assertEqual(H(raw), digest['uncompressed_sha256'])
            datasets[label] = list(map(json.loads, raw.splitlines()))
            self.assertEqual(len(datasets[label]), digest['count'])
        national = 'stage643-national-round18-stage642-incremental-intake.jsonl.gz.b64.txt'
        incoming = {q['id']: q for q in map(json.loads, gzip.decompress(base64.b64decode(
            (W / national).read_bytes())).splitlines()) if q['review_lane']
            == 'formation_pending_outside_replayed_national_archival_queue'}
        resolved = {q['id']: q for q in datasets['models']}
        held = {q['id'] for q in datasets['remaining']}
        self.assertEqual(len(resolved), receipt['model_bindings'])
        self.assertEqual(len(held), len(datasets['remaining']))
        self.assertEqual(set(resolved) | held, set(incoming))
        self.assertFalse(set(resolved) & held)
        for key in ('membership_changed', 'frequency_changed', 'production_changed', 'global_representative_certified'):
            self.assertIs(receipt[key], False)
        for uid, row in resolved.items():
            previous = incoming[uid]
            for field in ('id', 'lexeme_id', 'lexical_head_id', 'sense_id',
                          'word', 'language', 'family', 'pos', 'decision_id'):
                self.assertEqual(row[field], previous[field])
            self.assertIn(row['source_locus'], previous['source_loci'])
            self.assertIn(row['evidence_id'], previous['evidence_ids'])
            self.assertTrue(row['documented_model'].startswith(
                f"stage643:model:{row['family'].split(':')[-1]}:{row['language']}:"))
            self.assertIsNone(row['frequency_F'])
            self.assertIs(row['production'], False)
        textus = [row for row in resolved.values() if row['parent_formation_bridge']]
        self.assertEqual(len(textus), 36)
        for row in textus:
            self.assertEqual(row['family'], 'et11:family:tex')
            self.assertEqual(row['parent_formation_bridge']['model'], row['documented_model'])
            self.assertEqual(row['parent_formation_bridge']['earlier_formation'][:2], ['texere', 'textus'])
        archived_compounds = [row for row in resolved.values() if 'evidence_reference' in row]
        self.assertEqual(len(archived_compounds), 35)
        for row in archived_compounds:
            self.assertEqual(row['method'], 'native_compound')
            self.assertEqual(row['pos'], 'noun')
            self.assertIsInstance(row['component_template_slot'], int)
            self.assertEqual(len(row['evidence_reference']['row_sha256']), 64)
        competition = set()
        for model in datasets['competitor-handoff']:
            self.assertEqual(model['for_streams'], [5, 6])
            self.assertEqual(model['representative_status'], 'exact_frequency_comparison_required')
            lexemes = set()
            for group in model['candidates']:
                self.assertNotIn(group['lexeme_id'], lexemes)
                lexemes.add(group['lexeme_id'])
                for scope in group['membership_ids']:
                    self.assertNotIn(scope, competition)
                    competition.add(scope)
                    row = resolved[scope]
                    self.assertEqual(row['documented_model'], model['documented_model'])
                    self.assertEqual(row['lexeme_id'], group['lexeme_id'])
                    self.assertIn(row['sense_id'], group['sense_ids'])
        self.assertEqual(competition, set(resolved))

if __name__=='__main__':unittest.main()

"""Pin exact French source points, model parity, and combined resume contract."""
import gzip
import hashlib
import json
from pathlib import Path
import unittest

PACK=Path(__file__).parent/'closeout-replay-20261206'


class ExactFrequencyIncrement(unittest.TestCase):
    def test_exact_corpus_point_can_precede_model_without_changing_admission(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-luminiscencia-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        receipt = json.loads((PACK / 'exact-corpes-luminiscencia-frequency-dual-replay.json').read_text())
        self.assertEqual(receipt['evidence_packet_sha256'], digest)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['rank_before'], receipt['rank_after'])
        self.assertEqual(receipt['new_source_points'], 1)
        self.assertEqual(receipt['verified_sense_frequencies'], 0)
        self.assertTrue({'membership', 'model', 'residual'} <= set(receipt['immutables_checked']))
        change, = receipt['frequency_intervals_changed']
        self.assertEqual(change['lexeme'], 'et11:lexeme:6743')
        self.assertGreater(change['after_F'][0], change['before_F'][0])
        self.assertEqual(change['after_F'][1], change['before_F'][1])

    def test_exact_corpus_dignatario_preserves_the_existing_representative(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-dignatario-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        packet, = map(json.loads, gzip.decompress(proof).splitlines())
        self.assertEqual(packet['raw_loci'], [[196092, 'N', 344, '1.868467', '13964']])
        self.assertEqual(packet['archived_bindings'][0]['model'], 'stage643:model:dign:es:latin-pivot:dignitas')
        receipt = json.loads((PACK / 'exact-corpes-dignatario-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-luminiscencia-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertEqual(receipt['evidence_packet_sha256'], digest)
        self.assertEqual(receipt['rank_before'], receipt['rank_after'])
        self.assertEqual(receipt['new_source_points'], 1)
        self.assertEqual(receipt['verified_sense_frequencies'], 0)
        change, = receipt['frequency_intervals_changed']
        self.assertEqual(change['after_F'], packet['prospective_F'])
        self.assertGreater(change['after_F'][0], change['before_F'][0])
        self.assertEqual(change['after_F'][1], change['before_F'][1])
        self.assertLess(change['after_F'][1], 25.5218)

    def test_batch_es_corpus_resolves_comparisons_without_certifying_external_horizon(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-batch-eleven-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 11)
        self.assertTrue(all(not r['sense_IPM_certified'] and len(r['dictionary_heads']) == 2 for r in rows))
        receipt = json.loads((PACK / 'exact-corpes-batch-eleven-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-dignatario-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertEqual(receipt['evidence_packet_sha256'], digest)
        self.assertEqual(receipt['new_source_points'], 11)
        self.assertEqual(receipt['verified_sense_frequencies'], 0)
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 4)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'] - receipt['rank_before']['admitted_finite_winners'], 4)
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_second_corpus_batch_is_disjoint_and_rank_gain_stays_finite(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-batch-25-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        earlier = list(map(json.loads, gzip.decompress((PACK / 'es-corpes-batch-eleven-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 25)
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in earlier})
        receipt = json.loads((PACK / 'exact-corpes-batch-25-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-batch-eleven-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 25)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 2)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'] - receipt['rank_before']['admitted_finite_winners'], 5)
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_third_corpus_batch_is_disjoint_and_does_not_inflate_rank(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-batch-40-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        earlier = []
        for batch in ('eleven', '25'):
            earlier += list(map(json.loads, gzip.decompress((PACK / f'es-corpes-batch-{batch}-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 40)
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in earlier})
        receipt = json.loads((PACK / 'exact-corpes-batch-40-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-batch-25-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 40)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 2)
        self.assertEqual(receipt['rank_before']['admitted_finite_winners'], receipt['rank_after']['admitted_finite_winners'])
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_fourth_corpus_batch_is_disjoint_and_removes_only_strict_comparisons(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-batch-four-40-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        earlier = []
        for batch in ('eleven', '25', '40'):
            earlier += list(map(json.loads, gzip.decompress((PACK / f'es-corpes-batch-{batch}-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 40)
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in earlier})
        receipt = json.loads((PACK / 'exact-corpes-batch-four-40-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-batch-40-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 40)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 2)
        self.assertEqual(receipt['rank_before']['admitted_finite_winners'], receipt['rank_after']['admitted_finite_winners'])
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_impact_ranked_corpus_batch_eliminates_six_distinct_comparisons(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-batch-five-16-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        earlier = []
        for batch in ('eleven', '25', '40', 'four-40'):
            earlier += list(map(json.loads, gzip.decompress((PACK / f'es-corpes-batch-{batch}-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 16)
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in earlier})
        receipt = json.loads((PACK / 'exact-corpes-batch-five-16-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-batch-four-40-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 16)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 6)
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_reglaje_two_graphic_senses_reuse_one_existing_model(self):
        from replay_stage643_after_frequency import LATE_WAVES
        base, ((digest, name),) = LATE_WAVES['es-reglaje-graphic']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        self.assertEqual(len(rows), len({r['sense'] for r in rows}))
        self.assertEqual(len({r['lexeme'] for r in rows}), 1)
        self.assertEqual({r['proof']['exact_authorized_scope_locus'][-1] for r in rows}, {0, 1})
        self.assertEqual({r['documented_model'] for r in rows}, {'stage643:model:regul:es:french-pivot:regler'})
        self.assertEqual({r['documented_first_component'] for r in rows}, {'-er'})
        receipt = json.loads((PACK / 'exact-es-reglaje-graphic-dual-replay.json').read_text())
        self.assertEqual(receipt['input_index_sha256'], base)
        self.assertEqual(receipt['packet_sha256'], digest)
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertEqual((receipt['new_bindings'], receipt['new_models']), (2, 0))
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 2)
        self.assertEqual(receipt['rank_before']['admitted_finite_winners'], receipt['rank_after']['admitted_finite_winners'])

    def test_late_german_lexical_points_use_the_pinned_whole_lemma_evidence(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'dlex-late-21-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        first = list(map(json.loads, gzip.decompress((PACK / 'de-dlex-eight-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(rows), len({r['lexeme'] for r in rows}))
        self.assertEqual(len(rows), 21)
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in first})
        self.assertTrue(all(not r['sense_IPM_certified'] and not r['token_POS_certified'] and not r['fresh_exact_lemma_member_verified'] for r in rows))
        receipt = json.loads((PACK / 'exact-dlex-late-21-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-es-reglaje-graphic-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['replay_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 21)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before'], receipt['rank_after'])

    def test_conversacion_social_derivation_closes_only_its_exact_archival_scope(self):
        from replay_stage643_after_frequency import LATE_WAVES
        base, ((digest, name),) = LATE_WAVES['es-conversacion-thll']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        row, = map(json.loads, gzip.decompress(proof).splitlines())
        self.assertEqual(row['scope'], 'et11:membership:12533')
        self.assertEqual(row['documented_model'], 'stage643:model:vert:es:latin-pivot:verso')
        self.assertEqual(row['documented_first_component'], '-āre:frequentative')
        self.assertEqual(len(row['proof']['exact_paths']), 2)
        self.assertFalse(row['frequency_transferred'] or row['membership_changed'])
        receipt = json.loads((PACK / 'exact-es-conversacion-thll-dual-replay.json').read_text())
        self.assertEqual(receipt['input_index_sha256'], base)
        self.assertEqual(receipt['packet_sha256'], digest)
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertEqual((receipt['new_bindings'], receipt['new_models']), (1, 0))
        self.assertEqual(receipt['rank_before']['open_comparisons'] - receipt['rank_after']['open_comparisons'], 11)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'] - receipt['rank_before']['admitted_finite_winners'], 2)
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_exact_conversacion_frequency_keeps_the_lexical_competition_open(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-conversacion-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        row, = map(json.loads, gzip.decompress(proof).splitlines())
        self.assertEqual(row['raw_loci'], [[147122, 'N', 13726, '74.554004', '1445']])
        self.assertFalse(row['sense_IPM_certified'])
        receipt = json.loads((PACK / 'exact-corpes-conversacion-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-es-conversacion-thll-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['replay_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 1)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        self.assertEqual(receipt['rank_before'], receipt['rank_after'])
        change, = receipt['frequency_intervals_changed']
        self.assertEqual(change['lexeme'], 'et11:lexeme:12533')
        self.assertEqual(change['after_F'], row['prospective_F'])

    def test_french_bulk_points_bind_only_existing_lexemes_and_separate_competitor_lanes(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'fr-bulk-83-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        self.assertEqual(len(rows), len({(r['lexeme'], r['source']) for r in rows}))
        self.assertEqual((len(rows), len({r['lexeme'] for r in rows})), (83, 42))
        self.assertTrue(all(not r['sense_IPM_certified'] and len(r['dictionary_heads']) == 2 for r in rows))
        receipt = json.loads((PACK / 'exact-fr-bulk-83-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-corpes-conversacion-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 83)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        rank = json.loads((PACK / 'source-search-planning/fr-bulk-83-exact-rank-transition.json').read_text())
        self.assertEqual(rank['baseline_index_sha256'], previous)
        self.assertEqual(rank['new_index_sha256'], receipt['output_sha256']['index.sqlite'])
        self.assertEqual(rank['internal_open_comparisons'], [444, 442])
        self.assertEqual(len(rank['new_admitted_finite_leaders']), 2)
        self.assertEqual((len(rank['strictly_bounded_observed_outside_rows']), rank['affected_outside_models']), (39, 16))
        self.assertTrue(all(x['upper_F'] < x['lower_F'] for x in rank['strictly_bounded_observed_outside_rows']))
        self.assertEqual(rank['global_certified'], [0, 0])

    def test_french_strict_followup_keeps_the_external_horizon_open(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'fr-strict-18-source-lexical']
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        earlier = list(map(json.loads, gzip.decompress((PACK / 'fr-bulk-83-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual((len(rows), len({r['lexeme'] for r in rows})), (18, 10))
        self.assertFalse({r['lexeme'] for r in rows} & {r['lexeme'] for r in earlier})
        receipt = json.loads((PACK / 'exact-fr-strict-18-frequency-dual-replay.json').read_text())
        previous_receipt = json.loads((PACK / 'exact-fr-bulk-83-frequency-dual-replay.json').read_text())
        self.assertEqual(previous_receipt['output_sha256']['index.sqlite'], previous)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 18)
        self.assertEqual(receipt['rank_before'], previous_receipt['rank_after'])
        rank = json.loads((PACK / 'source-search-planning/fr-strict-18-exact-rank-transition.json').read_text())
        self.assertEqual(rank['baseline_index_sha256'], previous)
        self.assertEqual(rank['new_index_sha256'], receipt['output_sha256']['index.sqlite'])
        self.assertEqual(rank['internal_open_comparisons'], [442, 442])
        self.assertEqual(len(rank['new_admitted_finite_leaders']), 1)
        self.assertEqual((len(rank['strictly_bounded_observed_outside_rows']), rank['affected_outside_models']), (18, 10))
        self.assertTrue(all(x['upper_F'] < x['lower_F'] for x in rank['strictly_bounded_observed_outside_rows']))
        self.assertEqual(rank['global_certified'], [0, 0])

    def test_ponerla_exact_idiom_pins_derivative_rank_only(self):
        from replay_stage643_reviewed_late_cycle import PON_ROLE_ANCHOR, PON_ROLE_GATE
        gate = (PACK / 'exact-inherited-role-methodology-review-v6.json.gz').read_bytes()
        self.assertEqual(hashlib.sha256(gate).hexdigest(), PON_ROLE_GATE)
        before = json.loads(gzip.decompress((PACK / 'exact-inherited-role-methodology-review-v5.json.gz').read_bytes()))
        current = json.loads(gzip.decompress(gate))
        old_records = {r['scope']: r for r in before['exact_scope_reviews']}
        records = {r['scope']: r for r in current['exact_scope_reviews']}
        self.assertTrue(all(records[k] == v for k, v in old_records.items()))
        scope, = set(records) - set(old_records)
        proof = (PACK / 'es-ponerla-exact-clitic-role-evidence.json.gz').read_bytes()
        reason = json.loads(gzip.decompress(proof))['case']
        case = records[scope]
        self.assertEqual({k:v for k,v in case.items() if k != 'authority'}, reason)
        self.assertEqual(reason['word'], 'ponerla')
        self.assertTrue(reason['preserve_membership'])
        self.assertFalse(reason['direct_A_bypass_asserted'])
        receipt = json.loads((PACK / 'exact-es-ponerla-role-dual-replay.json').read_text())
        self.assertEqual(receipt['evidence_packet_sha256'], hashlib.sha256(proof).hexdigest())
        self.assertEqual(receipt['replay_sha256']['index.sqlite'], PON_ROLE_ANCHOR)
        self.assertEqual(receipt['exact_scope_excluded_from_derivative_competition'], scope)
        self.assertTrue(receipt['immutable_catalogue_queue_source_receipt'])
        self.assertEqual(receipt['metrics']['open_comparisons'], [442, 430])
        self.assertEqual(receipt['metrics']['admitted_finite_winners'], [1179, 1182])
        self.assertEqual(receipt['metrics']['globally_certified'], [0, 0])

    def test_spanish_specialist_noun_heads_gain_two_admitted_leaders(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES, PON_ROLE_ANCHOR
        (previous, (_, ((digest, name),))), = [
            row for row in FREQUENCY_WAVES.items()
            if row[1][0] == 'corpes-two-specialist-source-lexical']
        self.assertEqual(previous, PON_ROLE_ANCHOR)
        proof = (PACK / name).read_bytes()
        self.assertEqual(hashlib.sha256(proof).hexdigest(), digest)
        rows = list(map(json.loads, gzip.decompress(proof).splitlines()))
        self.assertEqual({r['word'] for r in rows}, {'homocigoto', 'dormancia'})
        self.assertTrue(all(not r['sense_IPM_certified'] and r['raw_pos'] == 'N' for r in rows))
        receipt = json.loads((PACK / 'exact-corpes-two-specialist-frequency-dual-replay.json').read_text())
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['new_source_points'], 2)
        self.assertEqual(receipt['rank_after']['open_comparisons'], receipt['rank_before']['open_comparisons'])
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'] - receipt['rank_before']['admitted_finite_winners'], 2)
        self.assertEqual(receipt['rank_after']['globally_certified'], 0)

    def test_exact_french_points_and_admitted_winners(self):
        from replay_stage643_reviewed_late_cycle import FREQUENCY_WAVES
        (baseline, (_, ((digest,name),))), = [row for row in FREQUENCY_WAVES.items() if row[1][0]=='fr-four-source-lexical']
        raw=(PACK/name).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        rows=list(map(json.loads,gzip.decompress(raw).splitlines()))
        self.assertEqual(len(rows),8)
        self.assertEqual({r['word'] for r in rows},{'habituel','intact','ferrugineux','excroissance'})
        self.assertTrue(all(not r['sense_IPM_certified'] and r['IPM'][0]==r['IPM'][1] for r in rows))
        receipt=json.loads((PACK/'exact-fr-four-frequency-dual-replay.json').read_text())
        previous=json.loads((PACK/'exact-fondeo-dual-replay.json').read_text())
        self.assertEqual(baseline,previous['replay_sha256']['index.sqlite'])
        self.assertEqual(receipt['evidence_packet_sha256'],digest)
        self.assertTrue(receipt['same_independent_outputs'])
        self.assertEqual(receipt['output_sha256']['remaining.jsonl.gz'],previous['replay_sha256']['remaining.jsonl.gz'])
        self.assertEqual(receipt['rank_before']['admitted_finite_winners'],995)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'],999)
        self.assertEqual(receipt['rank_after']['globally_certified'],0)

    def test_mixed_cycle_reuses_verified_morphology_and_frequency(self):
        r=json.loads((PACK/'reviewed-mixed-cycle-validation.json').read_text())
        f=json.loads((PACK/'exact-fr-four-frequency-dual-replay.json').read_text())
        self.assertEqual(r['checkpoint_sha256'],f['output_sha256']['index.sqlite'])
        self.assertEqual(r['replayed_from_cache'],['sensorial','fondeo','fr-four-source-lexical'])
        self.assertFalse(r['second_run_new_builds'] or r['stage_completed'])

    def test_fr_subtotal_and_bnc_contextual_updates_remain_distinct(self):
        a=json.loads((PACK/'exact-fr-eight-frequency-dual-replay.json').read_text())
        b=json.loads((PACK/'exact-bnc-five-contextual-dual-replay.json').read_text())
        self.assertEqual(a['new_source_points'],8)
        self.assertNotIn('new_contextual_lower_bounds',a)
        self.assertEqual(b['new_source_points'],0)
        self.assertEqual(b['new_contextual_lower_bounds'],5)
        self.assertEqual(a['output_sha256']['remaining.jsonl.gz'],b['output_sha256']['remaining.jsonl.gz'])
        self.assertEqual(a['rank_after']['admitted_finite_winners'],1003)
        self.assertEqual(b['rank_after']['admitted_finite_winners'],1008)
        self.assertEqual(b['verified_sense_frequencies'],0)
        raw=gzip.decompress((PACK/'bnc-five-exact-original-context-floors.json.gz').read_bytes())
        packet=json.loads(raw)
        self.assertEqual(sum(r['strict_lower_bound_typed_count'] for r in packet['rows']),26)
        self.assertEqual(len({x[0] for r in packet['rows'] for x in r['frozen_xml_offsets']}),13)
        self.assertEqual(packet['pins']['edition.zip'],'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5')

    def test_second_en_batch_preserves_unknown_global_gates(self):
        r=json.loads((PACK/'exact-bnc-ten-contextual-dual-replay.json').read_text())
        self.assertEqual((r['new_source_points'],r['new_contextual_lower_bounds']),(0,10))
        self.assertEqual(r['rank_after']['admitted_finite_winners'],1013)
        p=json.loads((PACK/'source-search-planning/current-acceptance-after-bnc-ten.json').read_text())
        self.assertEqual(r['output_sha256']['index.sqlite'],p['checkpoint_index_sha256'])
        self.assertEqual(p['ranks']['full_scope_certified'],0)
        self.assertFalse(p['stage_completed'])
        self.assertEqual(p['frequency_rollup']['source_points'],2951)
        self.assertEqual(p['frequency_rollup']['contextual_lower_bounds'],149)
        self.assertEqual(p['top_five']['not_a_unique_top_five_even_within_finite_comparison'],302)

    def test_spanish_original_pos_ledger_and_third_bnc_batch(self):
        e=json.loads((PACK/'exact-corpes-eight-frequency-dual-replay.json').read_text())
        self.assertEqual(e['new_source_points'],8)
        self.assertEqual(e['rank_after']['admitted_finite_winners'],1021)
        b=json.loads((PACK/'exact-bnc-thirteen-contextual-dual-replay.json').read_text())
        self.assertEqual(b['new_contextual_lower_bounds'],13)
        self.assertEqual(b['rank_after']['admitted_finite_winners'],1028)
        self.assertEqual(b['rank_after']['globally_certified'],0)
        self.assertEqual(e['output_sha256']['remaining.jsonl.gz'],b['output_sha256']['remaining.jsonl.gz'])
        p=json.loads((PACK/'source-search-planning/current-acceptance-after-bnc-thirteen.json').read_text())
        self.assertEqual(p['checkpoint_index_sha256'],b['output_sha256']['index.sqlite'])
        self.assertEqual(p['frequency_rollup']['source_points'],2959)
        self.assertEqual(p['frequency_rollup']['contextual_lower_bounds'],162)
        self.assertFalse(p['stage_completed'])

    def test_russian_original_strata_and_bnc_per_target_control_tier(self):
        r=json.loads((PACK/'exact-sharoff-five-frequency-dual-replay.json').read_text())
        self.assertEqual(r['new_source_points'],5)
        self.assertEqual(r['lexemes'],4)
        self.assertEqual(r['rank_after']['admitted_finite_winners'],1031)
        raw=gzip.decompress((PACK/'bnc-21-exact-approved-target-context-floors.json.gz').read_bytes())
        packet=json.loads(raw)
        self.assertEqual(packet['pins']['control_tier'],'exact_disjoint_original_document_controls_plus_target_count_not_whole_bags')
        self.assertEqual(sum(r['strict_lower_bound_typed_count'] for r in packet['rows']),67)
        b=json.loads((PACK/'exact-bnc-21-contextual-dual-replay.json').read_text())
        self.assertEqual(b['new_contextual_lower_bounds'],21)
        self.assertEqual(b['rank_after']['admitted_finite_winners'],1052)
        self.assertEqual(b['rank_after']['globally_certified'],0)
        self.assertEqual(r['output_sha256']['remaining.jsonl.gz'],b['output_sha256']['remaining.jsonl.gz'])
        p=json.loads((PACK/'source-search-planning/current-acceptance-after-bnc-21.json').read_text())
        self.assertEqual(p['checkpoint_index_sha256'],b['output_sha256']['index.sqlite'])
        self.assertEqual(p['frequency_rollup']['source_points'],2964)
        self.assertEqual(p['frequency_rollup']['contextual_lower_bounds'],183)
        self.assertFalse(p['stage_completed'])

    def test_owner_39_reconciled_without_binding_heritage(self):
        r=json.loads((PACK/'exact-bnc-35-contextual-dual-replay.json').read_text())
        self.assertEqual(r['new_contextual_lower_bounds'],35)
        self.assertEqual(r['rank_after']['admitted_finite_winners'],1076)
        self.assertEqual(r['rank_after']['captured_finite_winners'],177)
        q=json.loads((PACK/'source-search-planning/current-acceptance-after-bnc-35.json').read_text())
        self.assertEqual(q['initial_39_proposals']['outcomes'],
                         {'documented':36,'existing_binding_alias':2,'reviewed_source_disagreement':1})
        self.assertFalse(q['stage_completed'])
        self.assertEqual(q['ranks']['full_scope_certified'],0)
        self.assertEqual(q['checkpoint_index_sha256'],r['output_sha256']['index.sqlite'])

    def test_dlex_whole_lemma_does_not_assert_fresh_raw_or_token_pos(self):
        packet=list(map(json.loads,gzip.decompress((PACK/'de-dlex-eight-exact-lexical-points.jsonl.gz').read_bytes()).splitlines()))
        self.assertEqual(len(packet),8)
        self.assertTrue(all(not r['fresh_exact_lemma_member_verified'] and
                            not r['token_POS_certified'] and not r['sense_IPM_certified'] for r in packet))
        r=json.loads((PACK/'exact-dlex-eight-frequency-dual-replay.json').read_text())
        self.assertEqual(r['new_source_points'],8)
        self.assertEqual(r['rank_after'],r['rank_before'])
        summary=json.loads((PACK/'source-search-planning/current-acceptance-after-dlex-eight.json').read_text())
        self.assertEqual(summary['frequency_rollup']['source_points'],2972)
        self.assertEqual(summary['frequency_rollup']['contextual_lower_bounds'],218)
        self.assertEqual(summary['initial_39_proposals']['exact_scopes'],39)
        self.assertFalse(summary['stage_completed'])

    def test_exact_spanish_convergence_and_italian_frequency_are_separate(self):
        d=json.loads((PACK/'exact-refineria-dual-replay.json').read_text())
        self.assertEqual((d['new_bindings'],d['new_models']),(1,0))
        self.assertEqual(d['rank_after']['open_comparisons'],500)
        i=json.loads((PACK/'exact-itwac-degnamente-dual-replay.json').read_text())
        self.assertEqual((i['new_source_points'],i['new_contextual_lower_bounds']),(0,1))
        self.assertEqual(i['rank_after']['captured_finite_winners'],178)
        x=json.loads((PACK/'exact-es-convergence-dual-replay.json').read_text())
        self.assertEqual((x['new_bindings'],x['new_models']),(2,0))
        self.assertEqual(x['rank_after']['open_comparisons'],490)
        self.assertEqual(x['rank_after']['admitted_finite_winners'],1080)
        self.assertEqual(x['rank_after']['globally_certified'],0)
        p=json.loads((PACK/'source-search-planning/current-acceptance-after-es-convergence.json').read_text())
        self.assertEqual(p['ranks']['captured_under_separate_exact_literal_caps'],180)
        self.assertEqual(p['ordinary_archived_active_scopes']+p['protected_or_conflict_archived_active_scopes'],95)
        self.assertFalse(p['stage_completed'])

    def test_fr_disjoint_sources_can_narrow_one_lexeme_sequentially(self):
        from tempfile import TemporaryDirectory
        from verify_stage643_exact_frequency_increment import join_receipts
        with TemporaryDirectory() as td:
            a,b,packet,out=(Path(td)/x for x in ('a','b','packet','out'))
            flags=dict(membership_changes=0,model_binding_changes=0,protected_changes=0)
            first=dict(flags,input_index_sha256='start',output_sha256='middle',
                       counts=dict(new_lexical_source_points=1),
                       lexeme_changes=[dict(lexeme='L',word='numérique',before_F=[0,20],after_F=[1,20],source_evidence=['books'])])
            second=dict(flags,input_index_sha256='middle',output_sha256='end',
                        counts=dict(new_lexical_source_points=1),
                        lexeme_changes=[dict(lexeme='L',word='numérique',before_F=[1,20],after_F=[2,18],points=1)])
            packet.write_bytes(b'checked elsewhere by split and exact replica verification')
            a.write_text(json.dumps(first)); b.write_text(json.dumps(second))
            join_receipts(a,b,packet,out)
            result=json.loads(out.read_text())
            self.assertEqual(result['exact_source_points'],2)
            self.assertEqual(result['lexeme_changes'],[dict(lexeme='L',word='numérique',before_F=[0,20],after_F=[2,18],source_evidence=['books'],points=1)])
            second['lexeme_changes'][0]['before_F']=[0,20]
            b.write_text(json.dumps(second))
            with self.assertRaisesRegex(ValueError,'does not form an exact chain'):
                join_receipts(a,b,packet,out)

    def test_fr_missing_raw_pos_cell_is_distinct_from_numeric_zero(self):
        from decimal import Decimal
        from apply_verified_fr_pos_subtotals import optional_observed_ipm
        self.assertIsNone(optional_observed_ipm(''))
        self.assertEqual(optional_observed_ipm('0'),Decimal(0))
        self.assertEqual(optional_observed_ipm('58.134'),Decimal('58.134'))

    def test_exact_rank_only_replay_does_not_force_frequency_rebuild(self):
        from replay_stage643_reviewed_late_cycle import IT_DON_ROLE_ANCHOR
        r=json.loads((PACK/'verified-rank-and-frequency-tail-continuation.json').read_text())
        latest=json.loads((PACK/'exact-fr-late-sixteen-frequency-dual-replay.json').read_text())
        self.assertEqual(r['starting_sha256'],IT_DON_ROLE_ANCHOR)
        self.assertEqual(r['role_build_on_old_rank'],{'it-don-role':'built'})
        self.assertEqual(r['role_cache_check'],{'it-don-role':'reused'})
        self.assertEqual(r['checkpoint_sha256'],latest['output_sha256']['index.sqlite'])
        self.assertEqual(len(r['reused_confirmed_waves']),3)
        self.assertFalse(r['second_run_new_frequency_builds'] or r['stage_completed'])

    def test_exact_manual_editorial_bridge_is_not_generic_gloss_matching(self):
        from apply_sharoff_ru_ipm import exact_manual_editorial_bridge
        packet=(PACK/'ru-sharoff-late-manual-exact-lexical-point.jsonl.gz').read_bytes()
        body=json.loads(gzip.decompress(packet)); pin=hashlib.sha256(packet).hexdigest()
        self.assertTrue(exact_manual_editorial_bridge(body,pin))
        self.assertFalse(exact_manual_editorial_bridge(body,'unapproved'))
        self.assertFalse(exact_manual_editorial_bridge(dict(body,archive_gloss='руководящий'),pin))

    def test_exact_outside_noun_alias_only_changes_one_rank_envelope(self):
        from stage643_exact_outside_grammatical_alias import evidence
        name=PACK/'fr-habitante-3948-canonical-alias-review.jsonl.gz'
        q=evidence(name)
        r=json.loads((PACK/'exact-fr-habitante-alias-dual-replay.json').read_text())
        self.assertEqual(q['key'],'habitante\tnoun')
        self.assertEqual(r['models_changed'],[q['model']])
        self.assertEqual(r['rank_effect']['outside_open_after'],[])
        self.assertEqual(r['rank_effect']['F_after'],[51.00245481266677,70.43014243511627])
        self.assertIsNone(r['rank_effect']['captured_finite_winner'])
        self.assertFalse(r['frequency_mutations'] or r['catalogue_or_membership_mutations'] or r['stage_completed'])

    def test_second_outside_gender_alias_preserves_real_renegacion_competition(self):
        from stage643_exact_outside_grammatical_alias import evidence_rows
        name=PACK/'fr-two-outside-noun-canonical-aliases.jsonl.gz'
        self.assertEqual({q['key'] for q in evidence_rows(name)},{'habitante\tnoun','renégate\tnoun'})
        r=json.loads((PACK/'exact-fr-two-outside-aliases-dual-replay.json').read_text())
        self.assertEqual(r['rank_effect']['outside_open_after'],[['renégation\tnoun',100]])
        self.assertFalse(r['remaining_genuine_competitor']['strictly_dominated'])
        self.assertEqual(r['exact_exterior_aliases_noncompeting'],2)
        self.assertFalse(r['frequency_mutations'] or r['catalogue_or_membership_mutations'] or r['stage_completed'])

    def test_exact_history_join_covers_current_tail_without_admitting_anything(self):
        p=PACK/'source-search-planning'/'exact-history-reuse-census-after-fr-two-outside-aliases.json.gz'
        r=json.loads(gzip.decompress(p.read_bytes()))
        self.assertEqual(len({x['identity']['scope'] for x in r['rows']}),92)
        self.assertEqual(r['exact_previous_review_matches'],70)
        self.assertEqual(r['counts_by_action'],{'exact_next_evidence_already_defined':29,
                         'previous_review_reuse_before_search':42,
                         'protected_or_conflict_use_existing_exact_scope_only':21})
        for name,digest in r['review_packets'].items():
            self.assertEqual(hashlib.sha256((PACK/name).read_bytes()).hexdigest(),digest)
        self.assertFalse(r['catalogue_or_membership_mutations'] or r['frequency_mutations'] or r['exhaustion_claim'])

    def test_exact_pronominal_alternation_keeps_full_membership(self):
        r=json.loads((PACK/'exact-es-negarse-role-dual-replay.json').read_text())
        self.assertEqual(r['rank_before']['open_comparisons']-r['rank_after']['open_comparisons'],7)
        self.assertEqual(r['rank_after']['admitted_finite_winners'],1165)
        self.assertEqual(r['rank_after']['scopes'],91)
        self.assertTrue(r['retained_membership'])
        self.assertFalse(r['frequency_mutations'] or r['catalogue_or_membership_mutations'] or r['stage_completed'])

    def test_strict_book_ceiling_proves_one_outside_edge_only(self):
        r=json.loads((PACK/'exact-fr-puritaine-outside-upper-dual-replay.json').read_text())
        s=PACK/'source-search-planning'
        before=json.loads(gzip.decompress((s/'one-missing-outside-source-thresholds-after-es-negarse.json.gz').read_bytes()))
        after=json.loads(gzip.decompress((s/'one-missing-outside-source-thresholds-after-fr-puritaine.json.gz').read_bytes()))
        self.assertEqual(r['new_strict_external_dominance_proofs'],1)
        self.assertLess(r['candidate_F_upper_after'],r['confirmed_admitted_F_lower'])
        self.assertIn('puritaine',{q['word'] for q in before['requests']})
        self.assertNotIn('puritaine',{q['word'] for q in after['requests']})
        self.assertEqual((before['counts']['strict_conditional_edges'],after['counts']['strict_conditional_edges']),(68,67))
        self.assertFalse(r['frequency_point_mutations'] or r['catalogue_or_membership_mutations'] or r['stage_completed'])

    def test_exact_early_parallel_dignatario_binds_to_existing_model(self):
        r=json.loads((PACK/'exact-es-dignatario-dual-replay.json').read_text())
        self.assertEqual((r['new_bindings'],r['new_models']),(1,0))
        self.assertEqual(r['exact_scopes'],['et11:membership:3788'])
        self.assertEqual(r['rank_before']['open_comparisons']-r['rank_after']['open_comparisons'],2)
        self.assertEqual(r['rank_before']['admitted_finite_winners'],r['rank_after']['admitted_finite_winners'])
        self.assertFalse(r['rank_after']['globally_certified'] or r['stage_completed'])

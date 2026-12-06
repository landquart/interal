"""Static checkpoints and fail-closed provenance checks for CI."""
import gzip, hashlib, json, unittest
from pathlib import Path
from restore_stage643_locked_projection import LOCK, read_batch
from model_frequency_proof_gate import select

CONTAINER=Path(__file__).parent/'closeout-replay-20261206'
class VerifiedCloseoutCheckpoint(unittest.TestCase):
    def test_grada_nautical_reuses_existing_model_without_altering_frequency(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),)=LATE_WAVES['grada']
        previous=json.loads((CONTAINER/'es-manufactura-increment-receipt.json').read_text())
        self.assertEqual(baseline,previous['replay_sha256']['index.sqlite'])
        payload=(CONTAINER/packet).read_bytes()
        self.assertEqual(hashlib.sha256(payload).hexdigest(),digest)
        row,=map(json.loads,gzip.decompress(payload).splitlines())
        self.assertEqual(row['proof']['exact_authorized_scope_locus'][-1],4)
        self.assertEqual(row['lexeme'],row['parent_lexeme_id'])
        self.assertNotEqual(row['sense'],row['parent_sense_id'])
        self.assertFalse(row['membership_changed'] or row['frequency_transferred'] or row['protected'])
        receipt=json.loads((CONTAINER/'exact-grada-nautical-dual-replay.json').read_text())
        self.assertEqual(receipt['exact_scopes'],[row['scope']])
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertEqual((receipt['new_models'],receipt['new_bindings']),(0,1))
        self.assertEqual(receipt['rank_after']['open_comparisons'],520)
        self.assertEqual(receipt['rank_after']['admitted_finite_winners'],995)
        self.assertEqual(receipt['rank_after']['globally_certified'],0)
        plan_root=CONTAINER/'source-search-planning'
        scopes=json.loads(gzip.decompress((plan_root/'no-rework-campaigns-after-grada.json.gz').read_bytes()))
        self.assertNotIn(row['scope'],{x['scope'] for x in scopes['active']})
        self.assertEqual(scopes['distinct_unresolved_scopes'],100)
        self.assertEqual(scopes['index_sha256'],receipt['replay_sha256']['index.sqlite'])
        bounds=json.loads(gzip.decompress((plan_root/'archived-literal-spelling-caps-after-grada.json.gz').read_bytes()))
        self.assertEqual(bounds['input_index_sha256'],scopes['index_sha256'])
        self.assertEqual(bounds['visible_changes_before_after']['globally_certified'],[0,0])

    def test_sensorial_recipient_routes_converge_without_conflating_sensacion(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),)=LATE_WAVES['sensorial']
        prior=json.loads((CONTAINER/'exact-grada-nautical-dual-replay.json').read_text())
        self.assertEqual(baseline,prior['replay_sha256']['index.sqlite'])
        raw=(CONTAINER/packet).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        row,=map(json.loads,gzip.decompress(raw).splitlines())
        self.assertEqual(row['scope'],'et11:membership:868')
        self.assertEqual(row['documented_model'],'stage643:model:sent:es:latin-pivot:sensus')
        self.assertTrue(all('sensus' in route['path'][1] for route in row['proof']['historical_routes']))
        self.assertFalse(row['frequency_transferred'] or row['membership_changed'])
        receipt=json.loads((CONTAINER/'exact-sensorial-dual-replay.json').read_text())
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertEqual(receipt['rank_after']['open_comparisons'],512)
        self.assertEqual(receipt['rank_after']['globally_certified'],0)
        plan_root=CONTAINER/'source-search-planning'
        scopes=json.loads(gzip.decompress((plan_root/'no-rework-campaigns-after-sensorial.json.gz').read_bytes()))
        active={x['scope'] for x in scopes['active']}
        self.assertNotIn(row['scope'],active)
        self.assertIn('et11:membership:866',active)
        self.assertIn('et11:membership:10741',active)
        self.assertEqual(scopes['distinct_unresolved_scopes'],99)
        self.assertEqual(scopes['index_sha256'],receipt['replay_sha256']['index.sqlite'])

    def test_fondeo_anchors_exact_maritime_sense_and_reuses_ear(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),)=LATE_WAVES['fondeo']
        prior=json.loads((CONTAINER/'exact-sensorial-dual-replay.json').read_text())
        self.assertEqual(baseline,prior['replay_sha256']['index.sqlite'])
        raw=(CONTAINER/packet).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)
        row,=map(json.loads,gzip.decompress(raw).splitlines())
        self.assertEqual(row['documented_model'],'stage643:model:fund:es:native-suffix:denominal_verb:-ear')
        self.assertEqual(row['proof']['exact_authorized_scope_locus'][-1],0)
        self.assertIn('anclas',row['proof']['archive_gloss'])
        self.assertFalse(row['frequency_transferred'] or row['membership_changed'])
        receipt=json.loads((CONTAINER/'exact-fondeo-dual-replay.json').read_text())
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertEqual((receipt['new_models'],receipt['new_bindings']),(0,1))
        self.assertEqual(receipt['rank_after']['open_comparisons'],508)
        self.assertEqual(receipt['rank_after']['globally_certified'],0)
        root=CONTAINER/'source-search-planning'
        scopes=json.loads(gzip.decompress((root/'no-rework-campaigns-after-fondeo.json.gz').read_bytes()))
        self.assertEqual(scopes['distinct_unresolved_scopes'],98)
        self.assertEqual(scopes['index_sha256'],receipt['replay_sha256']['index.sqlite'])
        self.assertNotIn(row['scope'],{x['scope'] for x in scopes['active']})

    def test_exact_manufactura_and_no_repeat_current_queue(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),)=LATE_WAVES['manufactura']
        prior=json.loads((CONTAINER/'fr-judiciaire-increment-receipt.json').read_text())
        self.assertEqual(baseline,prior['replay_sha256']['index.sqlite'])
        path=CONTAINER/packet
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
        target,=map(json.loads,gzip.decompress(path.read_bytes()).splitlines())
        self.assertEqual(target['scope'],'et11:membership:82')
        self.assertEqual(target['documented_model'],'stage643:model:manu:es:latin-pivot:manufactura')
        self.assertEqual(target['documented_first_component'],'factura:lexical_compound')
        receipt=json.loads((CONTAINER/'es-manufactura-increment-receipt.json').read_text())
        latest=CONTAINER/'source-search-planning'
        p=json.loads(gzip.decompress((latest/'no-rework-campaigns-receipt.json.gz').read_bytes()))
        self.assertEqual(p['index_sha256'],receipt['replay_sha256']['index.sqlite'])
        active={x['scope'] for x in p['active']}
        aliases=set(p['excluded_from_repeat_search'])
        bases=set(p['retained_non_derivative_roles'])
        self.assertFalse((active&aliases) or (active&bases) or (bases&aliases))
        self.assertEqual(sum(map(len,(active,aliases,bases))),p['raw_archive_rows'])
        self.assertEqual(p['ordinary_article_search_rows_before']-p['ordinary_article_search_rows_after'],15)
        self.assertFalse(p['stage_completed'])
        self.assertNotIn(target['scope'],active)
        caps=json.loads(gzip.decompress((latest/'archived-literal-spelling-caps-current.json.gz').read_bytes()))
        self.assertEqual(caps['input_index_sha256'],p['index_sha256'])
        self.assertEqual(caps['visible_changes_before_after']['captured_finite_winners'],[176,177])

    def test_strict_spelling_bound_batch_reuses_real_documented_sources(self):
        path=CONTAINER/'source-search-planning/archived-literal-spelling-caps-receipt.json.gz'
        r=json.loads(gzip.decompress(path.read_bytes()))
        current=json.loads((CONTAINER/'fr-judiciaire-increment-receipt.json').read_text())
        self.assertEqual(r['input_index_sha256'],current['replay_sha256']['index.sqlite'])
        edges=r['proof_edges']
        unique={(e['language'],e['word']) for e in edges}
        self.assertEqual(r['unique_proof_requests'],len(unique))
        self.assertEqual(r['duplicate_research_avoided'],len(edges)-len(unique))
        strict=[e for e in edges if e['strictly_dominated']]
        self.assertEqual(len(strict),r['strictly_dominated_edges'])
        self.assertTrue(all(e['after_upper_F'] < e['incumbent_lower_F'] <= e['before_upper_F'] for e in strict))
        self.assertEqual(r['visible_changes_before_after']['globally_certified'],[0,0])
        self.assertEqual(r['visible_changes_before_after']['captured_finite_winners'],[176,177])
        self.assertEqual(sum(r[k] for k in ('membership_changes','model_binding_changes','frequency_changes')),0)

    def test_judiciaire_exact_latin_root_and_heteronym_hold_are_not_conflated(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),)=LATE_WAVES['judiciaire']
        bread=json.loads((CONTAINER/'es-pan-empanizado-increment-receipt.json').read_text())
        self.assertEqual(baseline,bread['replay_sha256']['index.sqlite'])
        receipt=json.loads((CONTAINER/'fr-judiciaire-increment-receipt.json').read_text())
        path=CONTAINER/packet
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
        target,=map(json.loads,gzip.decompress(path.read_bytes()).splitlines())
        self.assertEqual(target['scope'],'et11:membership:5685')
        self.assertEqual(target['documented_model'],'stage643:model:judic:fr:latin-pivot:iudicium')
        self.assertEqual(target['documented_first_component'],'-ium:denominal_act_or_office_noun')
        self.assertEqual(receipt['exact_scopes'],[target['scope']])
        self.assertEqual(receipt['new_models'],1)
        self.assertTrue(receipt['outputs_match_independently'])
        self.assertFalse(any(target[k] for k in ('protected','membership_changed','frequency_transferred')))
        hold=json.loads(gzip.decompress((CONTAINER/'source-search-planning/es-heteronym-5350-conditional.json.gz').read_bytes()))
        self.assertEqual(hold['identity']['id'],'et11:membership:5350')
        self.assertEqual(hold['replay_inputs']['index'],baseline)
        self.assertEqual(len(hold['hypotheses']),2)
        for label,model in hold['hypotheses'].items():
            self.assertNotIn(model,hold['scenarios']['held'])
            self.assertIsNone(hold['scenarios'][label][model]['admitted_finite_winner'])

    def test_empanizado_reuses_exact_approved_culinary_parent(self):
        from replay_stage643_after_frequency import LATE_WAVES
        baseline, ((digest, packet),) = LATE_WAVES['empanizado']
        old=json.loads((CONTAINER/'stage643-regional-reglaje-verified-increment.json').read_text())
        self.assertEqual(baseline,old['replay_sha256']['index.sqlite'])
        proof=json.loads((CONTAINER/'es-pan-empanizado-increment-receipt.json').read_text())
        data=(CONTAINER/packet).read_bytes()
        self.assertEqual(digest,hashlib.sha256(data).hexdigest())
        target,=map(json.loads,gzip.decompress(data).splitlines())
        self.assertEqual(target['parent_membership_id'],'et11:membership:13042')
        self.assertEqual(target['documented_model'],'stage643:model:pan:es:prefix:direction:in')
        self.assertEqual(target['proof']['archive_gloss'],'панированный')
        self.assertEqual(target['proof']['exact_authorized_scope_locus']['row'],8582)
        self.assertEqual(proof['exact_scopes'],[target['scope']])
        self.assertTrue(proof['outputs_match_independently'])
        self.assertEqual(proof['new_models'],0)
        self.assertEqual(proof['residual_archive_before']-proof['residual_archive_after'],1)
        self.assertFalse(any(target[k] for k in ('protected','membership_changed','frequency_transferred')))
        self.assertFalse(proof['stage_completed'])

    def test_post_frequency_increment_is_exact_and_preserves_canonical_baseline(self):
        from replay_stage643_after_frequency import BASELINE, BATCHES
        proof = json.loads((CONTAINER/'stage643-regional-reglaje-verified-increment.json').read_text())
        self.assertEqual(len(BATCHES), 1)
        digest, packet = BATCHES[0]
        body = (CONTAINER/packet).read_bytes()
        self.assertEqual(digest, hashlib.sha256(body).hexdigest())
        only, = gzip.decompress(body).decode().splitlines()
        row = json.loads(only)
        self.assertEqual(row['scope'], proof['exact_scope'])
        self.assertEqual(row['proof']['exact_authorized_scope_locus'][-1], 3)
        self.assertFalse(any(row[x] for x in ('protected', 'membership_changed', 'frequency_transferred')))
        self.assertEqual(proof['baseline_sha256'], BASELINE)
        self.assertEqual(proof['source_packet_sha256'], digest)
        self.assertEqual(proof['residual_archive_before'] - proof['residual_archive_after'], 1)
        self.assertEqual(set(proof['es_regul_possible_finite_top5_post'])
                         - set(proof['es_regul_possible_finite_top5_prior']), {row['documented_model']})
        self.assertTrue(proof['outputs_match_independently'])
        self.assertEqual(proof['globally_certified'], 0)
        self.assertFalse(proof['stage_completed'])

    def test_packets_are_pinned_disjoint_scope_specific(self):
        r=json.loads((CONTAINER/'applied-receipt.json').read_text())
        manifest=dict(line.split('\t') for line in (CONTAINER/'model-packets.tsv').read_text().splitlines())
        self.assertEqual(len(manifest),len(set(manifest.values())))
        bodies=[]
        for expected,name in manifest.items():
            path=CONTAINER/name
            raw=path.read_bytes() if path.is_file() else b''.join(p.read_bytes() for p in sorted(CONTAINER.glob(name+'.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),expected,name)
            bodies.append(raw)
        by_scope={}
        hashes=[]
        for raw in bodies:
            hashes.append(hashlib.sha256(raw).hexdigest())
            for ln in gzip.decompress(raw).splitlines():
                x=json.loads(ln)
                self.assertNotIn(x['scope'], by_scope)
                self.assertEqual(x['scope'],x['id'])
                self.assertTrue(x['first_component_proven'])
                self.assertFalse(any(x[k] for k in ('protected','membership_changed','frequency_transferred')))
                by_scope[x['scope']]=x
        self.assertEqual(sorted(hashes),r['applied_packets'])
        index=(CONTAINER/'applied-scope-ids.txt.gz').read_bytes()
        self.assertEqual(hashlib.sha256(index).hexdigest(),r['new_scope_id_gzip_sha256'])
        self.assertEqual(sorted(by_scope),gzip.decompress(index).decode().splitlines())
        self.assertEqual(len(by_scope),r['new_bindings'])
    def test_baseline_packets_are_valid(self):
        items=list(LOCK)[2:]
        self.assertEqual([len(read_batch(CONTAINER.parent/x)) for x in items],[274,66,23,213,39])
    def test_finite_leaders_are_not_global(self):
        r=json.loads((CONTAINER/'rank-receipt.json').read_text())
        c=r['counts']
        self.assertEqual(c['globally_certified'],0)
        self.assertLessEqual(c['captured_finite_winners'],c['admitted_finite_winners'])
        self.assertLessEqual(c['admitted_finite_winners'],c['documented_winners'])
        self.assertEqual(c['models_with_A_evidence'],0)
        self.assertEqual(c['finite_models_excluded_from_top5'],0)
        self.assertEqual(hashlib.sha256((CONTAINER/'heritage-scenarios.json').read_bytes()).hexdigest(),r['output_sha256']['heritage-rank-scenarios.json'])
    def test_french_delta_is_exact_locked_lexical_evidence(self):
        parts=sorted(CONTAINER.glob('fr-ipm-exact.jsonl.gz.part-*'))
        if not parts:self.skipTest('post-recovery French delta not present')
        raw=b''.join(p.read_bytes() for p in parts)
        h=hashlib.sha256(raw).hexdigest()
        self.assertEqual(h,'b9e97a735912503a4edb4e184108a635f1d85fc63150dff91d3535d91ea65684')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len(rows),125)
        r=json.loads((CONTAINER/'fr-frequency-applied-receipt.json').read_text())
        self.assertEqual(r['delta_sha256'],h)
        self.assertEqual(r['membership_changes'],0)
        self.assertEqual(r['model_binding_changes'],0)
    def test_spanish_delta_is_exact_locked_corpus_evidence(self):
        parts=sorted(CONTAINER.glob('es-ipm-exact.jsonl.gz.part-*'))
        if not parts:self.skipTest('post-recovery Spanish delta not present')
        raw=b''.join(p.read_bytes() for p in parts)
        h=hashlib.sha256(raw).hexdigest()
        self.assertEqual(h,'4d88e1037bccd9d0e88dfeca6fd3b5f46cab91ddd980beecd794e5a29eb3fcb4')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len(rows),46)
        self.assertTrue(all(not r['sense_IPM_certified'] for r in rows))
        r=json.loads((CONTAINER/'es-frequency-applied-receipt.json').read_text())
        self.assertEqual(r['delta_sha256'],h)
        self.assertEqual(r['membership_changes'],0)
        self.assertEqual(r['model_binding_changes'],0)
    def test_italian_frequency_locks_exclusive_lexical_points(self):
        raw=(CONTAINER/'stage643-itwac-exact.jsonl.gz').read_bytes()
        h=hashlib.sha256(raw).hexdigest()
        self.assertEqual(h,'96d2517e3210afc4b8fa55b37a87fa50e4065a7d8158c7ca69564b120f4253da')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len({(r['lexeme'],r['source']) for r in rows}),8)
        self.assertTrue(all(not r['sense_IPM_certified'] and r['language']=='it' for r in rows))
        r=json.loads((CONTAINER/'it-frequency-applied-receipt.json').read_text())
        self.assertEqual(r['delta_sha256'],h)
        self.assertEqual(sum(r[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
        final=json.loads((CONTAINER/'rank-receipt.json').read_text())
        next_receipt=json.loads((CONTAINER/'ru-frequency-applied-receipt.json').read_text())
        self.assertEqual(next_receipt['input_index_sha256'],r['output_sha256'])
    def test_russian_lexical_points_and_national_archive_agreement(self):
        parts=sorted(CONTAINER.glob('ru-ipm-exact.jsonl.gz.part-*'))
        raw=b''.join(p.read_bytes() for p in parts)
        h=hashlib.sha256(raw).hexdigest()
        self.assertEqual(h,'a65a4d04f22d0d8714495514806d3c2e79251546bffb0cfe257396a0e4a3a8df')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len({(r['lexeme'],r['source']) for r in rows}),190)
        self.assertEqual(len({r['lexeme'] for r in rows}),111)
        self.assertTrue(all(not r['sense_IPM_certified'] and r['language']=='ru' for r in rows))
        r=json.loads((CONTAINER/'ru-frequency-applied-receipt.json').read_text())
        self.assertEqual(r['delta_sha256'],h)
        self.assertEqual(sum(r[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
        final=json.loads((CONTAINER/'rank-receipt.json').read_text())
        de=json.loads((CONTAINER/'de-frequency-applied-receipt.json').read_text())
        self.assertEqual(de['input_index_sha256'],r['output_sha256'])
        it2=json.loads((CONTAINER/'it-frequency-applied-receipt-2.json').read_text())
        self.assertEqual(de['output_sha256'],it2['input_index_sha256'])
        fr2=json.loads((CONTAINER/'fr-frequency-applied-receipt-2.json').read_text())
        es2=json.loads((CONTAINER/'es-frequency-applied-receipt-2.json').read_text())
        self.assertEqual(it2['output_sha256'],fr2['input_index_sha256'])
        self.assertEqual(fr2['output_sha256'],es2['input_index_sha256'])
        fr3=json.loads((CONTAINER/'fr-frequency-applied-receipt-3.json').read_text())
        it3=json.loads((CONTAINER/'it-frequency-applied-receipt-3.json').read_text())
        self.assertEqual(es2['output_sha256'],fr3['input_index_sha256'])
        self.assertEqual(fr3['output_sha256'],it3['input_index_sha256'])
        fr4=json.loads((CONTAINER/'fr-frequency-applied-receipt-4.json').read_text())
        it4=json.loads((CONTAINER/'it-frequency-applied-receipt-4.json').read_text())
        self.assertEqual(it3['output_sha256'],fr4['input_index_sha256'])
        self.assertEqual(fr4['output_sha256'],it4['input_index_sha256'])
        es3=json.loads((CONTAINER/'es-frequency-applied-receipt-3.json').read_text())
        self.assertEqual(it4['output_sha256'],es3['input_index_sha256'])
        es4=json.loads((CONTAINER/'es-frequency-applied-receipt-4.json').read_text())
        self.assertEqual(es3['output_sha256'],es4['input_index_sha256'])
        last=es4['output_sha256']
        runner=(CONTAINER.parent/'replay_stage643_closeout.sh').read_text()
        if 'frequency-batch-ledger-20261206.json' in runner:
            runner+='\n'+(CONTAINER/'frequency-batch-ledger-20261206.json').read_text()
        packets=(('fused',84),) if 'stage643-itwac-exact-fused.jsonl.gz' in runner else (
                 (('5',39),('6',14)) if 'stage643-itwac-exact-6.jsonl.gz' in runner else ())
        if 'stage643-itwac-exact-8.jsonl.gz' in runner:packets=packets+(('8',62),)
        for name,count in packets:
            stage=json.loads((CONTAINER/f'it-frequency-applied-receipt-{name}.json').read_text())
            self.assertEqual(stage['input_index_sha256'],last)
            last=stage['output_sha256']
            raw=b''.join(x.read_bytes() for x in sorted(CONTAINER.glob(f'stage643-itwac-exact-{name}.jsonl.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),stage['delta_sha256'])
            checks=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
            self.assertEqual(len({(q['lexeme'],q['source']) for q in checks}),count)
            self.assertEqual(stage['counts']['new_lexical_source_points'],count)
            self.assertEqual(sum(stage[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
        if 'itwac-contextual-floor-packet.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'it-frequency-applied-receipt-context.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            frozen=(CONTAINER/'itwac-contextual-floor-packet.jsonl.gz').read_bytes()
            ctl=(CONTAINER/'itwac-contextual-floor-corpus-controls.json').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(frozen).hexdigest())
            self.assertEqual(step['control_sha256'],hashlib.sha256(ctl).hexdigest())
            self.assertEqual(step['counts']['new_contextual_lower_bounds'],4)
            self.assertEqual(step['new_positive_points'],0)
            for x in map(json.loads,gzip.decompress(frozen).splitlines()):
                self.assertFalse(x['sense_IPM_certified'])
                self.assertFalse(x['lexical_IPM_point_certified'])
                self.assertLess(x['proposed_IPM_interval'][0],x['proposed_IPM_interval'][1])
        if 'bnc-provenance-contextual-floor-proof.json' in runner:
            step=json.loads((CONTAINER/'bnc-frequency-applied-receipt-context.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'bnc-provenance-contextual-floor-proof.json').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['new_contextual_lower_bounds'],1)
            self.assertEqual(step['new_positive_points'],0)
            x=json.loads(raw)
            self.assertEqual(x['strict_lower_bound_typed_count'],152)
            self.assertFalse(x['sense_IPM_certified'])
        if 'apply_bnc_six_document_floors.py' in runner:
            step=json.loads((CONTAINER/'bnc-six-frequency-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(z.read_bytes() for z in sorted(CONTAINER.glob('bnc-six-document-floors.json.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts'],{'new_contextual_lower_bounds':6,'new_typed_profiles':1})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes','new_positive_points')),0)
            rows=json.loads(gzip.decompress(raw))['rows']
            self.assertEqual([x['strict_lower_bound_typed_count'] for x in rows],[259,233,2139,2472,588,423])
            self.assertTrue(all(not x['sense_IPM_certified'] and x['IPM'][0]<x['IPM'][1] for x in rows))
            applied=set(gzip.decompress((CONTAINER/'applied-scope-ids.txt.gz').read_bytes()).decode().splitlines())
            self.assertIn('s642:membership:db76b6d21f12a9d5cf9f8941c8c3a6a65b86f5d83a6707c9eb31899444934666',applied)
            self.assertNotIn('s642:membership:bf3e996d32433092812e5c4b3c92f9472c84a9d13b0d0c967160d20e042b0cb0',applied)
        if 'apply_itwac_linked_profiles.py' in runner:
            step=json.loads((CONTAINER/'it-dic-benedizione-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'it-dic-benedizione-exact-ipm.jsonl.gz').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['new_lexical_source_points'],1)
            q=json.loads(gzip.decompress(raw))
            self.assertEqual((q['word'],q['IPM'],q['sense_IPM_certified']),('benedizione',[8.096847,8.096847],False))
            step=json.loads((CONTAINER/'it-dic-shared-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'it-dic-shared-source-controls.json').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts'],{'new_distinct_source_points':2,'lexical_profiles':4,'new_typed_profiles':4})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
        if 'it-four-extra-exact-points.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'it-four-extra-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'it-four-extra-exact-points.jsonl.gz').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts'],{'lexemes':4,'new_lexical_source_points':4,'newly_typed_lexemes':4})
            values={q['word']:q for q in map(json.loads,gzip.decompress(raw).splitlines())}
            self.assertEqual(set(values),{'abitazione','cognizione','emozione','corporazione'})
            self.assertTrue(all(not q['sense_IPM_certified'] and q['IPM'][0]==q['IPM'][1] for q in values.values()))
        if 'apply_itwac_strict_lower.py' in runner:
            step=json.loads((CONTAINER/'it-dic-strict-contextual-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'it-dic-strict-contextual-floor-packet.jsonl.gz').read_bytes()
            ctl=(CONTAINER/'it-dic-strict-contextual-controls.json').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['control_sha256'],hashlib.sha256(ctl).hexdigest())
            self.assertEqual(step['counts'],{'lexemes':2,'new_contextual_lower_bounds':2,'newly_typed_lexemes':2})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes','new_positive_points')),0)
            for x in map(json.loads,gzip.decompress(raw).splitlines()):
                self.assertEqual(len(x['original_raw_case_loci']),1)
                self.assertEqual(x['both_case_accounting_controls'][1]['actual'],0)
                self.assertFalse(x['sense_IPM_certified'])
        if 'fr-fourteen-fused-exact-points.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'fr-fourteen-fused-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'fr-fourteen-fused-exact-points.jsonl.gz').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts'],{'lexemes':14,'new_lexical_source_points':28,'newly_typed_lexemes':14})
            records=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(q['word'],q['source']) for q in records}),28)
            self.assertEqual({q['word'] for q in records},{'exporter','confluence','nutritif','inoculer','pédestre','revers',
                'enquête','assimiler','raffinement','archaïque','sanatorium','consonne','dissection','subséquent'})
            both=[z for f in ('fr-six-more-exact-points.jsonl.gz','fr-eight-more-exact-points.jsonl.gz')
                  for z in map(json.loads,gzip.decompress((CONTAINER/f).read_bytes()).splitlines())]
            self.assertEqual(records,sorted(both,key=lambda a:(a['lexeme'],a['source'])))
            self.assertTrue(all(not q['sense_IPM_certified'] and q['IPM'][0]==q['IPM'][1] for q in records))
        if 'apply_dlex_typed_subset.py' in runner:
            step=json.loads((CONTAINER/'dlexdb-v2-seven-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'dlexdb-v2-seven-applied-evidence.json.gz').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts'],{'lexemes':7,'new_lexical_points':7,'newly_typed_lexemes':7})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            source=(CONTAINER/'dlexdb-v2-seven-raw-receipt.json.gz').read_bytes()
            packet=json.loads(gzip.decompress(raw))
            self.assertEqual(packet['raw_packet_sha256'],hashlib.sha256(source).hexdigest())
            proof=json.loads(gzip.decompress(source))
            self.assertEqual(sum(map(len,proof['selected_rows'].values())),37)
            self.assertEqual({q['word']:q['raw_typed_rows'] for q in packet['proofs']},proof['selected_rows'])
            self.assertTrue(all(not q['sense_IPM_certified'] and q['source_IPM'][0]==q['source_IPM'][1] for q in packet['proofs']))
        if 'ruwac-exact-adjectives.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'ruwac-adjective-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('ruwac-exact-adjectives.jsonl.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],95)
            self.assertEqual(step['counts']['new_lexical_source_points'],95)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({x['lexeme'] for x in q}),95)
            self.assertTrue(all(x['source'].startswith('ru/ruwac.') and x['open_corpora']['POS']=='ADJF'
                and x['raw_lines'][0][2]=='a' and not x['sense_IPM_certified'] for x in q))
        if 'sharoff-exact-remaining-nouns-and-verbs.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'sharoff-exact-remaining-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('sharoff-exact-remaining-nouns-and-verbs.jsonl.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],159)
            self.assertEqual(step['counts']['new_lexical_source_points'],281)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q}),281)
            self.assertNotIn('проспект',{x['word'] for x in q})
            self.assertEqual({x['open_corpora']['POS'] for x in q},{'NOUN','INFN'})
            self.assertTrue(all(not x['sense_IPM_certified'] for x in q))
        if 'dlexdb-v2-eighteen-broad-evidence.json.gz' in runner:
            step=json.loads((CONTAINER/'dlexdb-v2-eighteen-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('dlexdb-v2-eighteen-broad-evidence.json.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],18)
            self.assertEqual(step['counts']['new_lexical_points'],18)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=json.loads(gzip.decompress(raw))['proofs']
            self.assertEqual(sum(len(x['raw_typed_rows']) for x in q),255)
            self.assertTrue(all(not x['sense_IPM_certified'] for x in q))
        if 'fr-mass-strict-and-display.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'fr-mass-strict-display-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('fr-mass-strict-and-display.jsonl.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],38)
            self.assertEqual(step['counts']['new_lexical_source_points'],65)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q}),65)
            self.assertFalse({'monocle','importer','récession','transaction'} & {x['word'] for x in q})
            self.assertTrue(all(not x['sense_IPM_certified'] for x in q))
        if 'itwac-replay175-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-19-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'itwac-replay175-contextual-floors.jsonl.gz').read_bytes()
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],19)
            self.assertEqual(step['counts']['raised_F'],19)
            self.assertEqual(sum(step['counts'][k] for k in ('IPM_points','membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({x['lexeme'] for x in q}),19)
            self.assertTrue(all(not x['sense_IPM_certified'] and not x['lexical_IPM_point_certified'] for x in q))
        if 'fr-mass-curated-polysemy-and-contextualiser.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'fr-mass-curated-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('fr-mass-curated-polysemy-and-contextualiser.jsonl.gz.part-*')))
            self.assertEqual(step['delta_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(step['counts']['lexemes'],24)
            self.assertEqual(step['counts']['new_lexical_source_points'],46)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q}),46)
            self.assertFalse({'monocle','importer','récession','transaction','dormance','nutrition'} & {x['word'] for x in q})
            self.assertTrue(all(not x['sense_IPM_certified'] for x in q))
        if 'es-corpes-strict-delta-179.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'es-corpes-strict-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'es-corpes-strict-delta-179.jsonl.gz').read_bytes()
            audit=json.loads((CONTAINER/'es-corpes-strict-validation-179.json').read_text())
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['delta_sha256'],audit['packet_sha256'])
            self.assertEqual(step['counts'],{'lexemes':34,'new_lexical_source_points':34,'newly_typed_lexemes':34})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q}),34)
            self.assertTrue(all(x['language']=='es' and not x['sense_IPM_certified'] and x['IPM'][0]==x['IPM'][1] for x in q))
            self.assertTrue(all(x['raw_loci'] and x['archived_bindings'] and len(x['dictionary_heads'])==2 for x in q))
            fr=json.loads(gzip.decompress((CONTAINER/'fr-judiciaire-sensitivity-verified-179.json.gz').read_bytes()))
            self.assertEqual(fr['identity'][0]['scope'],'et11:membership:5685')
            self.assertEqual(len(set(fr['scenario_outcomes'])-{'held'}),3)
            self.assertTrue(all(not model['global_certified'] for state in fr['scenario_outcomes'].values() for model in state.values()))
        if 'es-corpes-curated-combined-179.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'es-corpes-curated-combined-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('es-corpes-curated-combined-179.jsonl.gz.part-*')))
            audit=json.loads((CONTAINER/'es-corpes-curated-combined-validation-179.json').read_text())
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['delta_sha256'],audit['sha256'])
            self.assertEqual(step['counts'],{'lexemes':51,'new_lexical_source_points':51,'newly_typed_lexemes':51})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            earlier=list(map(json.loads,gzip.decompress((CONTAINER/'es-corpes-strict-delta-179.jsonl.gz').read_bytes()).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q+earlier}),85)
            self.assertTrue(all(x['language']=='es' and not x['sense_IPM_certified'] and x['IPM'][0]==x['IPM'][1] for x in q))
            self.assertEqual(sorted(x['points'] for x in audit['locked_inputs']),[22,29])
        if 'es-corpes-curated-poly-c-179.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'es-corpes-curated-final-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'es-corpes-curated-poly-c-179.jsonl.gz').read_bytes()
            audit=json.loads((CONTAINER/'es-corpes-curated-poly-c-validation-179.json').read_text())
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['delta_sha256'],audit['packet_sha256'])
            self.assertEqual(step['counts'],{'lexemes':7,'new_lexical_source_points':7,'newly_typed_lexemes':7})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            q=list(map(json.loads,gzip.decompress(raw).splitlines()))
            raw_earlier=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('es-corpes-curated-combined-179.jsonl.gz.part-*')))
            earlier=list(map(json.loads,gzip.decompress(raw_earlier).splitlines()))
            strict=list(map(json.loads,gzip.decompress((CONTAINER/'es-corpes-strict-delta-179.jsonl.gz').read_bytes()).splitlines()))
            self.assertEqual(len({(x['lexeme'],x['source']) for x in q+earlier+strict}),92)
            self.assertTrue(all(x['language']=='es' and not x['sense_IPM_certified'] and x['IPM'][0]==x['IPM'][1] for x in q))
            a=json.loads(gzip.decompress((CONTAINER/'fr-interpreter-sensitivity-verified-183.json.gz').read_bytes()))
            self.assertEqual(a['identity'][0]['scope'],'et11:membership:387')
            self.assertEqual(len(set(a['scenario_outcomes'])-{'held'}),2)
            p=json.loads(gzip.decompress((CONTAINER/'panettone-sensitivity-verified-183.json.gz').read_bytes()))
            self.assertEqual(set(p['scenarios']),{'fr','es','it'})
            self.assertEqual((p['membership_changes'],p['model_changes'],p['global_certifications']),(0,0,0))
            for lang,c in p['scenarios'].items():
                self.assertEqual(c['identity'][0]['language'],lang)
                self.assertEqual(len(set(c['scenario_outcomes'])-{'held'}),2)
        if 'itwac-replay182-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-29-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('itwac-replay182-contextual-floors.jsonl.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'lexemes':29,'raised_F':29,'new_positive_F':29,'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0})
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            old=list(map(json.loads,gzip.decompress((CONTAINER/'itwac-replay175-contextual-floors.jsonl.gz').read_bytes()).splitlines()))
            self.assertEqual(len({(v['source'],v['lexeme']) for v in x+old}),48)
            self.assertTrue(all(not v['sense_IPM_certified'] and not v['lexical_IPM_point_certified'] for v in x))
            self.assertEqual([v['lemma'] for v in x if v['proposed_IPM_interval'][1] is None],['modalità'])
        if 'itwac-replay187-math-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-20-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('itwac-replay187-math-contextual-floors.jsonl.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'lexemes':20,'raised_F':20,'new_positive_F':20,'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0})
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            raw_earlier=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('itwac-replay182-contextual-floors.jsonl.gz.part-*')))
            earlier=list(map(json.loads,gzip.decompress(raw_earlier).splitlines()))
            old=list(map(json.loads,gzip.decompress((CONTAINER/'itwac-replay175-contextual-floors.jsonl.gz').read_bytes()).splitlines()))
            self.assertEqual(len({(v['source'],v['lexeme']) for v in x+earlier+old}),68)
            self.assertTrue(all(not v['sense_IPM_certified'] and not v['lexical_IPM_point_certified'] for v in x))
            plan=(CONTAINER/'source-search-planning/itwac-minimum-context-action-plan.json.gz').read_bytes()
            self.assertEqual({v['rank_plan_sha256'] for v in x},{hashlib.sha256(plan).hexdigest()})
        if 'bnc-five-round-before-lookup.json.gz' in runner:
            step=json.loads((CONTAINER/'bnc-round-before-lookup-five-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('bnc-five-round-before-lookup.json.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'new_contextual_lower_bounds':5,'new_typed_profiles':4})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes','new_positive_points')),0)
            x=json.loads(gzip.decompress(raw))['rows']
            self.assertEqual({r['word']:r['strict_lower_bound_typed_count'] for r in x},
                             {'action':483,'attention':490,'consequence':349,'position':662,'revoke':192})
            self.assertTrue(all(not r['sense_IPM_certified'] and r['IPM'][1]==r['prior_IPM'][1] and r['IPM'][0]>r['prior_IPM'][0] for r in x))
            fr=json.loads(gzip.decompress((CONTAINER/'fr-luminescent-sensitivity-187.json.gz').read_bytes()))
            self.assertEqual(fr['identity'][0]['scope'],'et11:membership:6736')
            self.assertEqual(len(set(fr['scenario_outcomes'])-{'held'}),2)
        if 'itwac-replay189-math-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-24-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('itwac-replay189-math-contextual-floors.jsonl.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'lexemes':24,'raised_F':24,'new_positive_F':24,'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0})
            old=[(CONTAINER/'itwac-replay175-contextual-floors.jsonl.gz').read_bytes()]
            for pattern in ('itwac-replay182-contextual-floors.jsonl.gz.part-*','itwac-replay187-math-contextual-floors.jsonl.gz.part-*'):
                old.append(b''.join(p.read_bytes() for p in sorted(CONTAINER.glob(pattern))))
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            all_rows=x+[v for a in old for v in map(json.loads,gzip.decompress(a).splitlines())]
            self.assertEqual((len(all_rows),len({(v['source'],v['lexeme']) for v in all_rows})),(92,92))
            self.assertTrue(all(not v['sense_IPM_certified'] and not v['lexical_IPM_point_certified'] for v in x))
            plan=(CONTAINER/'source-search-planning/itwac-minimum-context-action-plan-189.json.gz').read_bytes()
            self.assertEqual({v['rank_plan_sha256'] for v in x},{hashlib.sha256(plan).hexdigest()})
            self.assertEqual([v['lemma'] for v in x if v['proposed_IPM_interval'][1] is None],['regime'])
        if 'bnc-exact-sole-literal-two.json.gz' in runner:
            step=json.loads((CONTAINER/'bnc-sole-literal-two-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'bnc-exact-sole-literal-two.json.gz').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'new_lexical_source_points':2,'new_typed_profiles':1})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            x=json.loads(gzip.decompress(raw))['proofs']
            self.assertEqual({r['word']:r['source_IPM'] for r in x},
                             {'credibility':[10.271814,10.271814],'finality':[1.419682,1.419682]})
            fr=json.loads(gzip.decompress((CONTAINER/'fr-exact-reformation-boundary-189.json.gz').read_bytes()))
            self.assertEqual(set(fr['results']),{'solvant','rétrospectif'})
            self.assertEqual((fr['actual_binding_changes'],fr['actual_membership_changes'],fr['global_certifications']),(0,0,0))
        if 'ru189-exact-final-six.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'ru189-exact-final-six-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'ru189-exact-final-six.jsonl.gz').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts']['new_lexical_source_points'],6)
            self.assertEqual(step['counts']['lexemes'],4)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            r=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertEqual(len({(q['lexeme'],q['source']) for q in r}),6)
            self.assertEqual({q['word'] for q in r},{'резолюция','режим','юриспруденция','формат'})
            self.assertTrue(all(not q['sense_IPM_certified'] and q['IPM'][0]==q['IPM'][1] for q in r))
        if 'itwac-replay191-math-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-16-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=b''.join(p.read_bytes() for p in sorted(CONTAINER.glob('itwac-replay191-math-contextual-floors.jsonl.gz.part-*')))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'lexemes':16,'raised_F':16,'new_positive_F':16,'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0})
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertTrue(all(not v['sense_IPM_certified'] and not v['lexical_IPM_point_certified'] for v in x))
            plan=(CONTAINER/'source-search-planning/itwac-minimum-context-action-plan-191.json.gz').read_bytes()
            self.assertEqual({v['rank_plan_sha256'] for v in x},{hashlib.sha256(plan).hexdigest()})
        if 'fr-191-fifteen-exact-points.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'fr-191-fifteen-exact-points-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'fr-191-fifteen-exact-points.jsonl.gz').read_bytes()
            audit=json.loads((CONTAINER/'fr-191-fifteen-exact-points-validation.json').read_text())
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['delta_sha256'],audit['sha256'])
            self.assertEqual(step['counts']['new_lexical_source_points'],15)
            self.assertEqual(step['counts']['lexemes'],12)
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
        if 'fr-n52-pos-subtotals-all-191.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'fr-n52-pos-subtotals-applied-receipt.json').read_text())
            self.assertEqual(step['input_index_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'fr-n52-pos-subtotals-all-191.jsonl.gz').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'new_lexical_source_points':7,'lexemes':6,'already_applied':0})
            self.assertEqual(sum(step[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            plain=list(map(json.loads,gzip.decompress((CONTAINER/'fr-191-fifteen-exact-points.jsonl.gz').read_bytes()).splitlines()))
            self.assertEqual(len({(v['source'],v['lexeme']) for v in x+plain}),22)
            self.assertTrue(all(not v['sense_IPM_certified'] for v in x))
        if 'itwac-replay195-math-contextual-floors.jsonl.gz' in runner:
            step=json.loads((CONTAINER/'itwac-8-context-floors-applied-receipt.json').read_text())
            self.assertEqual(step['input_sha256'],last)
            last=step['output_sha256']
            raw=(CONTAINER/'itwac-replay195-math-contextual-floors.jsonl.gz').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),step['delta_sha256'])
            self.assertEqual(step['counts'],{'lexemes':8,'raised_F':8,'new_positive_F':8,'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0})
            x=list(map(json.loads,gzip.decompress(raw).splitlines()))
            self.assertTrue(all(not v['sense_IPM_certified'] and not v['lexical_IPM_point_certified'] for v in x))
            plan=(CONTAINER/'source-search-planning/itwac-minimum-context-action-plan-195.json.gz').read_bytes()
            self.assertEqual({v['rank_plan_sha256'] for v in x},{hashlib.sha256(plan).hexdigest()})
            self.assertEqual({v['lemma'] for v in x},{'esclamare','contesto','desolato','salamoia','nutriente','alterco','insegna','secante'})
        if 'frequency-batch-ledger-20261206.json' in runner:
            ledger=json.loads((CONTAINER/'frequency-batch-ledger-applied-receipt.json').read_text())
            manifest=(CONTAINER/'frequency-batch-ledger-20261206.json').read_bytes()
            self.assertEqual(ledger['manifest_sha256'],hashlib.sha256(manifest).hexdigest())
            self.assertEqual(ledger['count'],len(json.loads(manifest)['batches']))
            self.assertEqual(ledger['starting_sqlite_sha256'],ledger['steps'][0]['input_index_sha256'])
            self.assertEqual(ledger['final_sqlite_sha256'],last)
            self.assertEqual(ledger['final_sqlite_sha256'],ledger['steps'][-1]['output_index_sha256'])
            self.assertEqual(sum(ledger[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
            for x,y in zip(ledger['steps'],ledger['steps'][1:]):
                self.assertEqual(x['output_index_sha256'],y['input_index_sha256'])
        self.assertEqual(final['inputs']['index'],last)
        census=json.loads((CONTAINER/'integration-census-receipt.json').read_text())
        self.assertEqual(census['index_sha256'],last)
        self.assertEqual(census['unique_scope_models'],1853)
        self.assertEqual(census['mismatches'],[])
    def test_criar_scope_roles_are_diagnostic_only(self):
        raw=(CONTAINER/'es-criar-base-role.jsonl.gz').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'05017a84563633c9fdacb1f3ad9ab59e3e02c5a5b046a7287424652f823c65ac')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len({r['scope'] for r in rows}),11)
        self.assertTrue(all(r['preserves_membership'] and r['model_assignment'] is None for r in rows))
        plan=json.loads((CONTAINER/'remaining-plan-receipt.json').read_text())
        import re
        runner=(CONTAINER.parent/'replay_stage643_closeout.sh').read_text()
        names=re.findall(r'--base-role "\$pack/([^"]+)"',runner)
        refs=[json.loads(line) for name in names
              for line in gzip.decompress((CONTAINER/name).read_bytes()).splitlines()]
        self.assertTrue(all(r['preserves_membership'] and r['model_assignment'] is None for r in refs))
        self.assertEqual(len({r['scope'] for r in refs}),len(refs))
        self.assertEqual(plan['counts']['base_role_proven_model_gate_not_changed'],len(refs)+len(plan.get('archival_base_roles_kept_in_index',[])))
        self.assertEqual(sum(plan['counts'].values()),plan['queue_rows'])
        self.assertEqual(plan['admission_changes'],0)
        self.assertFalse(plan['stage_complete'])
    def test_dlexdb_applied_only_qualified_lexical_points(self):
        raw=(CONTAINER/'stage643-dlexdb-exact.jsonl.gz').read_bytes()
        h=hashlib.sha256(raw).hexdigest()
        self.assertEqual(h,'1f39d7340adb5b8ef6b704725b139ac566a9a66e23e95ffa83774271692ea54a')
        rows=[json.loads(line) for line in gzip.decompress(raw).splitlines()]
        self.assertEqual(len({r['lexeme'] for r in rows}),21)
        self.assertTrue(all(not r['sense_IPM_certified'] and r['language']=='de' for r in rows))
        r=json.loads((CONTAINER/'de-frequency-applied-receipt.json').read_text())
        self.assertEqual(r['delta_sha256'],h)
        self.assertEqual(sum(r[k] for k in ('membership_changes','model_binding_changes','protected_changes')),0)
    def test_independent_review_does_not_duplicate_inter_act(self):
        raw=(CONTAINER/'fr-fac-inter-pon-ten-delta.jsonl.gz').read_bytes()
        rows={r['scope']:r for r in map(json.loads,gzip.decompress(raw).splitlines())}
        model='stage643:model:inter:fr:native-compound:act'
        self.assertEqual({rows['et11:membership:'+n]['documented_model'] for n in ('380','391','392')},{model})
        raw=(CONTAINER/'fr-reg-regul-delta.jsonl.gz').read_bytes()
        self.assertNotIn('et11:membership:12945',{r['scope'] for r in map(json.loads,gzip.decompress(raw).splitlines())})
    def test_second_italian_frequency_does_not_recount_first(self):
        a,b=((CONTAINER/f).read_bytes() for f in ('stage643-itwac-exact.jsonl.gz','stage643-itwac-exact-2.jsonl.gz'))
        one,two=({(r['source'],r['lexeme']) for r in map(json.loads,gzip.decompress(raw).splitlines())} for raw in (a,b))
        self.assertEqual((len(one),len(two),len(one&two)),(8,8,0))
        rec=json.loads((CONTAINER/'it-frequency-applied-receipt-2.json').read_text())
        self.assertEqual(rec['delta_sha256'],hashlib.sha256(b).hexdigest())
        self.assertEqual(rec['counts']['new_lexical_source_points'],8)
    def test_recovered_original_serial_proofs_match_projection(self):
        import tempfile
        from importlib.util import module_from_spec, spec_from_file_location
        spec = spec_from_file_location("verify_original_serial_provenance", CONTAINER/"verify_original_serial_provenance.py")
        proof_verifier = module_from_spec(spec)
        spec.loader.exec_module(proof_verifier)
        with tempfile.TemporaryDirectory() as d:
            folder=CONTAINER/'original-serial-provenance'
            suffix,graph=Path(d)/'suffix.gz',Path(d)/'graph.gz'
            for path,glob in ((suffix,'exact-suffix-delta.jsonl.gz.part-*'),(graph,'graph-delta.jsonl.gz.part-*')):
                path.write_bytes(b''.join(p.read_bytes() for p in sorted(folder.glob(glob))))
            result=proof_verifier.verify(CONTAINER.parent/'serial-graph-manifest.json.gz.b64.txt',suffix,graph)
            self.assertEqual((result['suffix_events'],result['graph_events'],result['total_events']),(248,26,274))
            self.assertTrue(result['source_index_unchanged'])
    def test_two_more_frequency_lanes_do_not_overlap_their_first_lanes(self):
        def read(pattern):
            return {(r['lexeme'],r['source']) for r in map(json.loads,gzip.decompress(
                b''.join(p.read_bytes() for p in sorted(CONTAINER.glob(pattern)))).splitlines())}
        for lang,n in (('fr',23),('es',9)):
            one,two=read(lang+'-ipm-exact.jsonl.gz.part-*'),read(lang+'-ipm-exact-2.jsonl.gz')
            self.assertEqual(len(two),n)
            self.assertFalse(one & two)
    def test_original_baseline_event_ledger_is_retained(self):
        import lzma
        folder=CONTAINER/'original-baseline-ledger'
        packed=b''.join(p.read_bytes() for p in sorted(folder.glob('baseline-original-evidence-ledger.jsonl.xz.part-*')))
        self.assertEqual(hashlib.sha256(packed).hexdigest(),'77cca5eabdf5af385c3a0eca95835f5d520a0ce7cdb8c0092649eb4ed7eb7d36')
        rows=[json.loads(line) for line in lzma.decompress(packed).splitlines()]
        self.assertEqual(len({r['seq'] for r in rows}),670)
        self.assertTrue(all(isinstance(r['payload'],str) and isinstance(json.loads(r['payload']),dict) for r in rows))
        comparison=json.loads((folder/'replay-comparison-summary.json').read_text())
        self.assertTrue(comparison['passed'])
        self.assertEqual(comparison['current_sqlite_sha256'],json.loads((CONTAINER/'rank-receipt.json').read_text())['inputs']['index'])
    def test_authority_conflict_revisions_do_not_apply_disputed_rows(self):
        rejected=json.loads(gzip.decompress((CONTAINER/'superseded-conflicting-model-claims.json.gz').read_bytes()))
        self.assertEqual({x['scope'] for x in rejected},{'et11:membership:13117','et11:membership:13045'})
        applied=set(gzip.decompress((CONTAINER/'applied-scope-ids.txt.gz').read_bytes()).decode().splitlines())
        self.assertFalse(applied & {x['scope'] for x in rejected})
        self.assertTrue(all(x['retained_for_full_index'] and not x['changes_membership'] and not x['changes_frequency'] for x in rejected))
    def test_later_archive_bridges_are_authority_locked(self):
        from apply_stage643_verified_increment import bridge_registry,later_bridge_identity,payload_sha
        reg=bridge_registry()
        self.assertEqual(len(reg),30)
        self.assertIn('et11:membership:12202',reg)
        i='et11:membership:1'; locus={'file':'removed_ipm_updated.tsv','row':2}
        common=dict(id=i,lexeme_id='l',sense_id='s',language='fr',word='x')
        current=dict(common,production=False,family='f',decision_id='d',evidence_ids=['e'],source_loci=[])
        old=dict(common,status='excluded_from_working_register',effective_state='role_unresolved',family_id=None,gloss='g',locator=locus)
        bridge=dict(scope=i,archive_gloss='g',archive_locus=locus,archive_identity_sha256=payload_sha(old),
                    current_intake_identity_sha256=payload_sha(current),current_intake_row_sha256=payload_sha(dict(current,gloss='g')),
                    current_decision_id='d',current_evidence_ids=['e'],archive_status=old['status'],archive_family=None,current_source_loci=[])
        proof=dict(archive_gloss='g',archive_locus=locus,intake_decision_id='d',intake_evidence_ids=['e'])
        entry={'authority':'fixed_642_intake'}
        self.assertEqual(later_bridge_identity(i,proof,entry,current,old,bridge,False),('l','s','f','fr','x'))
        for p,q,b in ((dict(proof,archive_gloss='different sense'),entry,False),(proof,entry,True),
                      (proof,{'authority':'previous_admitted_archive_scope'},False)):
            with self.assertRaises(ValueError):
                later_bridge_identity(i,p,q,current,old,bridge,b)
        applied=set(gzip.decompress((CONTAINER/'applied-scope-ids.txt.gz').read_bytes()).decode().splitlines())
        self.assertTrue({'et11:membership:12202','et11:membership:10845','et11:membership:12185'}<=applied)
        self.assertNotIn('et11:membership:822',applied)  # protected scent
        self.assertTrue({'et11:membership:10237','et11:membership:8855'}<=applied)
        loc=['es','edition',17,'digest',0]
        working=dict(old,status='working_included',family_id='f',locator={'file':'registry_ipm_updated.tsv','row':2})
        included=dict(current,language='es',source_loci=[loc]); working['language']='es'
        lock=dict(bridge,archive_status=working['status'],archive_family='f',archive_locus=working['locator'],
                  current_source_loci=[loc],archive_identity_sha256=payload_sha(working),
                  current_intake_identity_sha256=payload_sha(included),current_intake_row_sha256=payload_sha(dict(included,gloss='g')))
        exact=dict(proof,archive_locus=working['locator'],exact_frozen_article_locus=loc,source_edition_sha256='edition',
                   original_line=17,raw_sha256='digest',sense_slots={'0':['g']})
        self.assertEqual(later_bridge_identity(i,exact,entry,included,working,lock,False),('l','s','f','es','x'))
        with self.assertRaises(ValueError):
            later_bridge_identity(i,dict(exact,original_line=18),entry,included,working,lock,False)

    def test_equal_frequency_does_not_close_competition(self):
        def row(i,lo,hi,t):
            return dict(scope=i,lexeme=i,model='m',F=[lo,hi],confirmed_membership=True,
                        first_component_proven=True,exact_lexeme_frequency=t,excluded=False)
        self.assertIsNone(select('m',[row('a',10,20,True),row('b',0,10,False)],True)['representative_lexeme'])
        self.assertEqual(select('m',[row('a',10,20,True),row('b',0,9.99,False)],True)['representative_lexeme'],'a')
if __name__=='__main__':unittest.main()

#!/usr/bin/env python3
"""Materialize exact national comparison/frequency handoff without any merges."""
import argparse,collections,gzip,hashlib,json,sqlite3
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require

LANG=('en','de','ru')
TABLES=('stage643_national_competitor_evidence','stage643_v12_documented_de_comparisons',
        'stage643_v14_documented_national_comparisons','stage643_v21_indexed_national_morphology','stage643_v22_native_specific_formation',
        'stage643_v23_shared_exact_morphology_cohorts','stage643_v25_shared_native_and_historical_technical_cohorts',
        'stage643_v26_exact_national_morphology_roles','stage643_v27_exact_graph_and_technical_native_roles',
        'stage643_v28_exact_native_cross_family_roles','stage643_v30_english_primary_exact_historical_word_roles',
        'stage643_v31_de_verified_historical_technical_readings','stage643_v32_remaining_native_source_roles_and_limits','stage643_v33_exact_national_native_scoped_population',
        'stage643_v34_verified_national_scoped_compound_readings',
        'stage643_v35_exact_donor_and_technical_native_readings','stage643_v36_exact_specialist_morphology_readings',
        'stage643_v37_exact_primary_and_relational_national_readings','stage643_v38_exact_variant_and_compound_scope',
        'stage643_v39_exact_english_family_graph_readings','stage643_v40_exact_family_and_discipline_roles','stage643_v41_exact_shared_primary_pivot_scopes','stage643_v42_exact_native_first_event_roles','stage643_v44_exact_disambiguated_historical_parent_scopes','stage643_v46_exact_specialist_legal_and_german_source_roles','stage643_v47_exact_institutional_change_and_specialized_cohorts','stage643_v48_exact_commercial_material_and_german_cohorts','stage643_v49_exact_concept_model_and_specialized_cohorts','stage643_v50_exact_temporal_and_specialty_cohorts','stage643_v51_exact_form_sign_and_lineage_cohorts','stage643_v52_exact_reused_physical_national_cohorts','stage643_v53_exact_grammar_and_technical_national_cohorts','stage643_v55_exact_directional_and_sense_national_cohorts','stage643_v56_exact_lexical_function_growth_cohorts','stage643_v57_exact_classical_form_and_location_cohorts','stage643_v59_exact_moderation_and_model_cohorts','stage643_v61_exact_written_mark_and_sol_voc_cohorts','stage643_v63_exact_specialist_and_gap_cohorts','stage643_v65_exact_remaining_and_de_source_cohorts','stage643_v67_exact_next_and_intervallisch_cohorts','stage643_v68_exact_russian_source_handoff','stage643_v69_exact_documented_family_cohorts','stage643_v71_exact_recovered_typed_source_cohorts','stage643_v72_exact_literary_and_physical_cohorts','stage643_v73_exact_final_small_typed_cohorts','stage643_v74_exact_full_original_source_cohorts','stage643_v75_exact_independent_authorial_national_readings','stage643_v77_exact_animal_and_salt_source_roles','stage643_v79_exact_reused_english_reading_cohorts','stage643_v80_exact_linguistic_batch_en_and_de','stage643_v82_exact_tail_en_de_source_roles','stage643_v83_exact_remaining_english_typed_roles','stage643_v84_exact_technical_de_source_roles','stage643_v85_exact_de_native_morphology_tail','stage643_v86_exact_legacy_german_tail','stage643_v87_exact_recovered_en_de_documentary_roles','stage643_v88_exact_polysemy_and_motor_scope','stage643_v89_exact_process_labor_transport_roles','stage643_v90_exact_english_serial_or_independent_roles','stage643_v91_exact_estate_predate_and_staat_roles','stage643_v92_exact_printed_donor_source_roles','stage643_v93_exact_manager_motivus_schrift_roles','stage643_v95_exact_clipping_and_scribal_counterexamples','stage643_v96_exact_fin_success_natura_and_cursus','stage643_v97_exact_tend_signal_and_proposition','stage643_v98_exact_port_jac_and_formalis','stage643_v99_exact_ru_functional_root_handoffs','stage643_v100_exact_grad_habit_aktiv_manualis','stage643_v101_exact_alter_mobilis_sign','stage643_v102_exact_ped_and_stem_vowel_roles','stage643_v103_exact_state_redeliver_and_liefern','stage643_v104_exact_corp_and_vert','stage643_v105_exact_lumin_and_sent','stage643_v106_exact_fine_and_action','stage643_v107_exact_date_and_verified_rejoins','stage643_v108_documentary_origin_and_crosslane_scope','stage643_v109_exact_univers_maintain_context','stage643_v110_exact_natio_scope','stage643_v111_exact_factor_state_and_national_proofs','stage643_v112_exact_native_russian_scopes','stage643_v113_exact_cred_voc_form_sal','stage643_v114_exact_inter_pac_cresc_schrift','stage643_v115_exact_ced_and_formula','stage643_v116_exact_sign_de_and_pensio','stage643_v119_exact_sentiment_reg_and_struct','stage643_v121_exact_clam_data_labor_trah','stage643_v123_exact_en_affix')
CONFLICT30='stage643_v30_english_attested_first_event_conflicts'
RU29='stage643_v29_russian_scoped_literal_evidence'
RANK29='stage643_v29_documented_exact_archived_comparison_reassignment'
POLS=('stage643_exact_prior_rank_exclusion','stage643_v8_exact_scope_rank_pruning',
      'stage643_v9_internal_documented_rank_pruning','stage643_v10_exact_scope_rank_pruning','stage643_v11_exact_scope_rank_pruning')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def write_jsonl(p, rows):
    d=''.join(canon(x)+'\n' for x in rows).encode()
    p.write_bytes(gzip.compress(d,mtime=0))
    return dict(file=p.name,records=len(rows),uncompressed_sha256=hashlib.sha256(d).hexdigest(),sha256=digest(p))
def hashval(q):return hashlib.sha256(q.encode()).hexdigest()

def export(index,queue,out,lane):
    with sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True) as db:
        ledgers={x for x, in db.execute("select name from sqlite_schema")}
        proofs=collections.defaultdict(list); exact_anonymous=collections.defaultdict(list)
        for t in TABLES:
            if t not in ledgers:continue
            for m,ref,r,p in db.execute('select * from '+t+' order by 1,2,3'):
                v=json.loads(p)
                if v['language'] not in LANG:continue
                proof=dict(table=t,reading_key=r,source_proof_sha256=hashval(p),
                           classification=v.get('classification') or v.get('status') or 'typed_specific_source_proof',
                           scope_only=True)
                if v.get('origin_lock'):
                    require(t=='stage643_v108_documentary_origin_and_crosslane_scope' and v['lane']==lane and
                            len(v['origin_lock'])==5 and v['origin_lock'][2:4]==['prior:outside_open',None],
                            'anonymous documentary scope linkage could escape its exact prior locator')
                    exact_anonymous[(m,*v['origin_lock'])].append(dict(proof, anonymous_rank_identity_retained=True))
                else:proofs[m,ref].append(proof)
        if CONFLICT30 in ledgers:
            for m,ref,p in db.execute('select * from '+CONFLICT30+' order by 1,2'):
                v=json.loads(p)
                proofs[m,ref].append(dict(table=CONFLICT30,reading_key=v['word']+':'+v['pos'],source_proof_sha256=hashval(p),
                                           classification=v['classification'],scope_only=True,rank_category='external',
                                           difference_remains_with_other_reading_or_first_event=True))
        if RU29 in ledgers:
            for m,_,line,slot,p in db.execute('select * from '+RU29+' order by 1,2,3,4'):
                v=json.loads(p); cat,ref,*_=v['rank_context']
                proofs[m,ref].append(dict(table=RU29,reading_key=f'{line}:{slot}',source_proof_sha256=hashval(p),
                                       classification=v['classification'],scope_only=True,rank_category=cat))
        if RANK29 in ledgers:
            for m,p in db.execute("select model,payload from "+RANK29+" where rank_table='stage643_model_rank' order by model"):
                v=json.loads(p)
                if v['action']!='exact_true_archived_comparison_routed_to_existing_tactus':continue
                proofs[m,v['scope']].append(dict(table=RANK29,reading_key=v['sense'],source_proof_sha256=hashval(p),
                                                classification='genuine_same_model_archived_competitor_no_development_promotion',
                                                scope_only=True))
        evidence=list(load(queue)); origin=collections.defaultdict(list)
        for q in evidence:
            if q['language'] not in LANG:continue
            origin[q['model'],q['kind'],q['reference']].append(q)
        comparisons=[];lane_stats=collections.defaultdict(collections.Counter); models=[]
        for m,t in db.execute("select model,payload from stage643_model_rank order by model"):
            r=json.loads(t); k=r['language']
            if k not in LANG:continue
            p0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
            require(p0,'current pool missing')
            p=json.loads(p0[0]);f=p['representative_F_lower'];current=p['recorded_competitors']
            require(r['family']==p['family'] and r[KEY]==p['strict_recorded_representative'] and p['status']==r['current_recorded_pool_status'],'rank replay disagreement')
            counts=lane_stats[k];counts['models']+=1
            if r[KEY]:
                counts['strict_recorded_pool']+=1
                require(f is not None and all(x[-1]<f for x in current),'positive strict leader is invalid')
            if p['global_certified']:counts['global_certified']+=1
            archived=[]
            for i,(category,ref,u0,u) in enumerate(current):
                pz=[v for v in proofs.get((m,ref),[]) if v.get('rank_category',category)==category]
                pz+=exact_anonymous.get((m,hashval(p0[0]),i,category,ref,u),[])
                o=origin.get((m,category,ref),[])
                # Unproven identities must never be merged across projections,
                # POS or historically posited donor routes.
                outstanding = f is None or u>=f
                limits={'mixed_native_routes','typed_homograph_outside_frozen_slots','valid_component_not_exact_archived_reading'}
                unresolved_forms=[v for v in pz if v['classification'] in limits or 'conflict' in v['classification'] or 'hold' in v['classification']
                                  or 'partial' in v['classification'] or 'not_prove' in v['classification']
                                  or 'wrong' in v['classification'] or 'clipping_guard' in v['classification']
                                  or v.get('difference_remains_with_other_reading_or_first_event')]
                if category=='external' and unresolved_forms:
                    next_scope='documented_incomplete_or_conflicting_first_event_resolve_exact_scope'
                elif category=='external' and pz:
                    next_scope='source_proof_available_check_exact_admitted_reading_and_scope'
                elif category=='prior:archive_open' and any(v['classification']=='genuine_same_model_archived_competitor_no_development_promotion' for v in pz):
                    next_scope='archive_morphology_confirmed_keep_eligibility_and_frequency_work_separate'
                elif category=='external' and '\t' not in (ref or ''):
                    next_scope='establish_exact_pos_and_lexical_identity_before_historical_transfer'
                elif category=='external':
                    next_scope='obtain_first_formative_and_exact_reading_evidence'
                else:
                    next_scope='join_exact_archival_and_protected_identity_context'
                if not outstanding:next_scope += '_not_necessary_for_current_representative_but_retain_in_inventory'
                if outstanding:
                    counts['open_rank_comparisons']+=1
                    counts['open_rank_comparisons_with_scoped_proof']+=bool(pz)
                    counts['open_rank_comparisons_with_documented_morphology_limit']+=bool(unresolved_forms)
                comparisons.append(dict(lane=lane,model=m,language=k,family=r['family'],ref=ref,kind=category,
                     pool_sha256=hashval(p0[0]),rank_ordinal=i,old_F_upper=u0,current_F_upper=u,
                     comparator_can_affect_representative=outstanding,confirmed_F_floor=f,
                     proof_links=pz,next_verified_scope=next_scope,prior_occurrences=o,
                     unmerged_rank_identity=True,admissibility_not_inferred=True))
                if category!='external':archived.append((category,ref))
            modelproofs={v['lexeme']:v['F'] for v in r['documented_candidates']}
            models.append(dict(lane=lane,model=m,language=k,family=r['family'],current_status=p['status'],
                current_documented_F_intervals=modelproofs,documented_candidates=r['documented_candidates'],
                documented_representative=r['documented_representative'],strict_recorded_pool_representative=r[KEY],
                documented_possible=r['possible_documented_representatives'],records_still_open=len(p['unbounded_or_overlapping_recorded_competitors']),
                archive_contexts=archived,coverage_complete=p['coverage_complete'],global_certified=p['global_certified'],
                frequency_proofs_transferred_without_formative_admission=True,associative_strength_not_recalculated=True))
        out.mkdir(parents=True,exist_ok=True)
        rs=[dict(id=k,payload=json.loads(p)) for k,p in db.execute('select * from stage643_national_residual_reconciliation')]
        ar=[dict(id=k,payload=json.loads(p)) for k,p in db.execute('select * from stage643_national_archive_reconciliation')]
        require(len(rs)==36 and len(ar)==23,'original national residual coverage mismatch')
        freq=[]
        for i,k,w,lo,hi,p in db.execute("select id,language,word,F_lower,F_upper,payload from ipm_lexeme where language in ('en','de','ru') order by id"):
            x=json.loads(p)
            bind=[dict(scope=s,sense=v,model=m) for s,v,m in db.execute('''select m.id,m.sense_id,b.model_id
                 from binding b join membership m on b.membership_id=m.id where m.lexeme_id=? order by m.id''',(i,))]
            if not bind:continue
            freq.append(dict(lexeme=i,language=k,word=w,sources=x['IPM'],F=[lo,hi],live_scopes=bind,
                             sense_level_assignment_not_inferred=True))
    outfiles=[
        write_jsonl(out/f'{lane}-model-census.jsonl.gz',models),
        write_jsonl(out/f'{lane}-exact-recorded-competition.jsonl.gz',comparisons),
        write_jsonl(out/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz',freq),
        write_jsonl(out/f'{lane}-residual-scope-coverage.jsonl.gz',rs),
        write_jsonl(out/f'{lane}-archived-set-coverage.jsonl.gz',ar)]
    # The former mixed model's bare outside comparator must remain visible for
    # later identity/admissibility review, not transferred to either child by name.
    with sqlite3.connect(index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        if db.execute("select 1 from sqlite_schema where name='stage643_owner_postroot_model_split'").fetchone():
            displaced=[]
            for legacy,raw in db.execute('select legacy_model,payload from stage643_owner_postroot_model_split order by 1'):
                js=json.loads(raw);require(js['lane']==lane and js['no_broad_prefix_alias'],'split crossed projection or did not protect branch')
                displaced.append(dict(legacy_model=legacy,exact_scope_lookup=js['exact_scope_lookup'],
                    proof=js['proof_sha256'],underlying_provenance=js['unassigned_old_external'],not_an_admission=True))
            if db.execute("select 1 from sqlite_schema where name='stage643_owner_postroot_batch_model_split'").fetchone():
                for legacy,raw in db.execute('select legacy_model,payload from stage643_owner_postroot_batch_model_split order by 1'):
                    js=json.loads(raw);require(js['lane']==lane and not js['comparator_arrays_copied_to_children'],'batch split escaped current exact lane')
                    if js['legacy_model_survives']:continue
                    p0=json.loads(js['original_rank']['stage643_model_rank'][1])
                    if not p0['recorded_competitors']:continue
                    displaced.append(dict(legacy_model=legacy,exact_scope_lookup=js['exact_scope_routing'],
                        proof=js['packet_sha256'],underlying_provenance=p0['recorded_competitors'],
                        rank_mirrors_preserved_in_sqlite=True,identity_routing_held=True,not_an_admission=True))
            if db.execute("select 1 from sqlite_schema where name='stage643_owner_postroot_batch_model_split_history'").fetchone():
                for rev,legacy,raw in db.execute('select revision,legacy_model,payload from stage643_owner_postroot_batch_model_split_history order by 1,2'):
                    js=json.loads(raw);require(js['lane']==lane and js['revision']==rev and not js['comparator_arrays_copied_to_children'],'later batch split escaped current exact lane')
                    if js['legacy_model_survives']:continue
                    p0=json.loads(js['original_rank']['stage643_model_rank'][1])
                    if not p0['recorded_competitors']:continue
                    displaced.append(dict(revision=rev,legacy_model=legacy,exact_scope_lookup=js['exact_scope_routing'],
                        proof=js['packet_sha256'],underlying_provenance=p0['recorded_competitors'],
                        rank_mirrors_preserved_in_sqlite=True,identity_routing_held=True,not_an_admission=True))
            outfiles.append(write_jsonl(out/f'{lane}-model-split-unassigned-comparators.jsonl.gz',displaced))
    r=dict(lane=lane,database_sha256=digest(index),original_raw_queue_sha256=digest(queue),
           national_model_states={k:dict(v) for k,v in sorted(lane_stats.items())},outputs=outfiles,
           strict_rule='candidate ceiling strictly below incumbent floor; no equality clearance',no_frequency_assumption=True,
           corpus_coverage_or_admission_not_inferred=True)
    (out/f'{lane}-receipt.json').write_text(canon(r)+'\n')
    print(canon(r))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('index','queue','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=('less','cond'),required=True);a=p.parse_args()
    export(a.index,a.queue,a.out,a.lane)

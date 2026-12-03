"""Aggregate current measured gates without substituting diagnostics for acceptance."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip,json
from hashlib import sha256
from pathlib import Path
def read(work,name,h):
    a=gzip.decompress((work/name).read_bytes())
    if sha256(a).hexdigest()!=h:raise ValueError("unexpected snapshot")
    return [json.loads(s) for s in a.splitlines()]

def run(w,repo):
    q=lambda name:json.loads((w/name).read_text())
    link=q("integrated-model-scope-evidence-receipt.json")
    audit=q("experimental-model-index-acceptance-audit.json")
    calc=q("independent-actual-frequency-receipt.json")
    raw=q("raw-frequency-replay-receipt.json")
    f=q("cross-source-model-frontier-ranking-receipt.json")
    st=q("stanza-es-contributors-full-june2026-all-receipt.json")
    valor=q("valor-original-subtitle-noun-floor-2018-receipt.json")
    de=q("german-ag-historical-branches-receipt.json")
    de_prefix=q("german-historical-prefix-lanes-receipt.json")
    es_hist=q("spanish-nutritivo-documentary-lane-receipt.json")
    pfeifer=q("pfeifer-exact-head-priority-articles-receipt.json")
    pfeifer_expanded=q("pfeifer-exact-head-priority-articles.expanded-receipt.json")
    pfeifer_proof=q("german-pfeifer-priority-prefix-proofs-receipt.json")
    pfeifer_suffix=q("german-pfeifer-priority-suffix-proofs-receipt.json")
    canonical=q("reconciled-documentary-model-keys-receipt.json")
    fr_routes=q("fr-tlfi-priority-documentary-routes-receipt.json")
    fr_models=q("fr-tlfi-priority-classical-chains-receipt.json")
    pfeifer_exact=q("pfeifer-expanded-exact-editorial-paragraph-leads-receipt.json")
    pfeifer_serial=q("pfeifer-section-attested-serial-models-receipt.json")
    ru_routes=q("russian-vasmer-exact-head-formation-routes-receipt.json")
    ru_proof=q("russian-vasmer-classical-formation-chains-receipt.json")
    ru_freq=q("russian-vasmer-classical-frequency-receipt.json")
    ru_floors=q("russian-subtitle-exact-scoped-frequency-floors-receipt.json")
    treccani=q("it-treccani-exact-priority-articles-receipt.json")
    it_routes=q("it-treccani-priority-early-formations-receipt.json")
    it_freq=q("it-treccani-priority-typed-frequencies-receipt.json")
    fr_exp=q("fr-tlfi-expanded-early-models-receipt.json")
    it_sub=q("italian-subtitle-exact-plural-noun-frequency-receipt.json")
    fr_full=q("fr-tlfi-audited-exact-formation-cues.full-receipt.json")
    it_context=q("italian-2018-validated-context-frequency-lanes-receipt.json")
    gb=q("bnc-original-document-lexical-floors-receipt.json")
    gx=q("expanded-documentary-model-search-receipt.json")
    gx_f=q("expanded-outside-model-neighbor-spelling-bounds-receipt.json")
    ge=q("english-gcide-attested-first-models-receipt.json")
    sd=q("spanish-dicca-current-scope-index-witnesses-receipt.json")
    sf=q("spanish-dicca-attested-first-models-receipt.json")
    sfq=q("spanish-dicca-corpus-lexeme-frequencies-receipt.json")
    dfq=q("german-pfeifer-serial-dlex-scoped-frequencies-receipt.json")
    im=q("italian-treccani-classical-and-local-exact-models-receipt.json")
    iff=q("italian-treccani-expanded-typed-frequencies-receipt.json")
    ip=q("italian-strig-exact-existing-model-scopes-receipt.json")
    local=q("italian-costrittivo-bounded-competitor-receipt.json")
    bq=q("bnc-new-English-lexical-doc-lower-frequencies-receipt.json")
    ipub=q("it-treccani-exact-priority-articles.full-receipt.json")
    f48=q("french-tlfi-full-classical-formation-paths-receipt.json")
    ff48=q("french-tlfi-full-original-lexeme-frequencies-receipt.json")
    p49=q("verified-shared-classical-model-paths-receipt.json")
    c49=q("documentary-shared-classical-candidate-routes-receipt.json")
    f49=q("french-shared-classical-original-lexical-frequencies-receipt.json")
    i49=q("italian-shared-classical-original-lexical-frequencies-receipt.json")
    d49=q("german-shared-classical-original-lexical-frequencies-receipt.json")
    h=q("hermit-lookup-final-filter-provenance-receipt.json")
    g51=q("english-german-historical-subtitle-preimages-receipt.json")
    b51=q("bnc-original-frontier-additional-lexical-doc-floors-receipt.json")
    a51=q("stage643-development-family-alias-candidate-routes-receipt.json")
    p51=q("stage643-alias-source-bound-model-candidates-receipt.json")
    s52=q("french-original-parent-and-serial-models-receipt.json")
    f52=q("french-original-parent-and-serial-typed-frequencies-receipt.json")
    e53=q("english-gcide-supplementary-first-models-receipt.json")
    b53=q("bnc-original-supplementary-gcide-floors-receipt.json")
    e53roles=q("english-gcide-donor-role-audit-receipt.json")
    fb54=q("french-original-book-observed-spelling-caps-receipt.json")
    wb54=q("wacky-outside-exact-original-spelling-census-receipt.json")
    q54=q("stage643-frequency-evidence-target-plan-receipt.json")
    e55=q("english-shared-latin-verified-bridges-receipt.json")
    w55=q("wacky-open-attested-preimage-conditional-floors-receipt.json")
    f56=q("french-extended-verified-latin-bridges-receipt.json")
    b56=q("french-extended-verified-latin-bridge-typed-frequencies-receipt.json")
    own57=q("development-alias-current-owner-registry-corroboration-receipt.json")
    b57=q("bnc-document-wordform-reconciled-lexical-floors-receipt.json")
    c57=q("french-strig-con-observed-competitive-horizon-receipt.json")
    r57=q("stage643-frequency-only-rebased-model-frontier-receipt.json")
    q58=q("three-language-old-frequency-frontier-typed-evidence-receipt.json")
    it58=q("italian-original-subtitle-frontier-noun-frequencies-receipt.json")
    p59=q("exact-classical-participle-parent-bridges-receipt.json")
    b59=q("bnc-document-participial-supplement-lexical-floors-receipt.json")
    old59=q("spanish-audientia-historic-competitor-receipt.json")
    independent59=q("stage643-independent-validation-metadata-preflight.json")
    p60=q("known-classical-prefix-direct-archived-scopes-receipt.json")
    p61=q("independently-reviewed-source-role-model-deltas-receipt.json")
    fr61=q("french-source-role-reconciled-original-frequencies-receipt.json")
    en61=q("bnc-document-reconciled-serial-source-lexical-floors-receipt.json")
    it61=q("italian-original-subtitle-frontier-predicate-frequencies-receipt.json")
    s62=q("verified-serial-second-wave-archive-histories-receipt.json")
    p62=q("verified-second-wave-independent-prefix-histories-receipt.json")
    b62=q("bnc-document-unresolved-English-frontier-floors-receipt.json")
    p63=q("french-classical-formation-frontier-reconciled-receipt.json")
    f63=q("french-classical-formation-frontier-original-frequencies-receipt.json")
    i63=q("italian-unresolved-original-frequency-profiles-receipt.json")
    d64=q("bnc-second-disjoint-document-links-receipt.json")
    b64a=q("bnc-document-unresolved-English-frontier-floors-plus-disjoint-witnesses-receipt.json")
    b64b=q("bnc-document-wordform-reconciled-lexical-floors-plus-disjoint-witnesses-receipt.json")
    p64=q("three-publisher-prefix-history-proofs-receipt.json")
    p65=q("classical-numbered-ancestor-roles-receipt.json")
    c65=q("verified-concedere-classical-prefix-roles-receipt.json")
    e65=q("bnc-document-numbered-classical-histories-lexical-floors-plus-disjoint-witnesses-receipt.json")
    f65=q("french-three-prefix-scope-original-frequencies-receipt.json")
    i65=q("italian-three-prefix-scope-original-frequencies-receipt.json")
    q65=q("three-language-concedere-original-typed-frequencies-receipt.json")
    p66=q("multilingual-shared-numbered-ancestor-histories-receipt.json")
    f66=q("french-shared-numbered-histories-original-frequencies-receipt.json")
    i66=q("italian-shared-numbered-histories-original-frequencies-receipt.json")
    d66=q("spanish-german-shared-numbered-histories-original-frequencies-receipt.json")
    p67=q("contactus-contagio-shared-first-history-receipt.json")
    f67=q("french-contact-lineage-original-frequencies-receipt.json")
    i67=q("italian-contact-lineage-original-frequencies-receipt.json")
    d67=q("spanish-german-contact-lineage-original-frequencies-receipt.json")
    r67=q("russian-contact-lineage-original-frequencies-receipt.json")
    b67=q("bnc-document-contact-lineage-lexical-floors-plus-disjoint-witnesses-receipt.json")
    p68=q("scrib-explicit-prefix-recipient-histories-receipt.json")
    ca68=q("stage643-pinned-adjacency-cache-parity-receipt.json")
    cd68=q("stage643-direct-adjacency-cache-parity-receipt.json")
    name72="latin-numbered-and-independent-lexical-branch-cohorts"
    s72=q(name72+"-receipt.json")
    f72=q("french-"+name72+"-original-frequencies-receipt.json")
    i72=q("italian-"+name72+"-original-frequencies-receipt.json")
    g72=q("spanish-german-"+name72+"-original-frequencies-receipt.json")
    e72=q("bnc-document-"+name72+"-lexical-floors-plus-disjoint-witnesses-receipt.json")
    s71=q("structura-independent-historical-branch-scopes-receipt.json")
    f71=q("french-struct-branch-original-frequencies-receipt.json")
    i71=q("italian-struct-branch-original-frequencies-receipt.json")
    ed71=q("spanish-german-struct-branch-original-frequencies-receipt.json")
    r71=q("russian-struct-branch-original-frequencies-receipt.json")
    e71=q("bnc-document-struct-branch-lexical-floors-plus-disjoint-witnesses-receipt.json")
    n70=q("natio-and-inter-exact-scope-models-receipt.json")
    f70=q("french-natio-inter-original-frequencies-receipt.json")
    i70=q("italian-natio-inter-original-frequencies-receipt.json")
    ed70=q("spanish-german-natio-inter-original-frequencies-receipt.json")
    r70=q("russian-natio-inter-original-frequencies-receipt.json")
    e70=q("bnc-document-natio-inter-lexical-floors-plus-disjoint-witnesses-receipt.json")
    p69=q("cross-recipient-pinned-latent-classical-pivots-receipt.json")
    f69=q("french-cross-recipient-pivots-original-frequencies-receipt.json")
    d69=q("spanish-german-cross-recipient-pivots-original-frequencies-receipt.json")
    r69=q("russian-cross-recipient-pivots-original-frequencies-receipt.json")
    b69=q("bnc-document-cross-recipient-pivots-lexical-floors-plus-disjoint-witnesses-receipt.json")
    nr69=q("non-regression-from-80a1dd2-receipt.json")
    historic=q("bound-outside-adverbs-working-hypotheses-receipt.json")
    more=q("bound-more-outside-working-scopes-receipt.json")
    old=json.loads((repo/"audit/associative-index-stage-5.5/final-receipt.json").read_text())
    freeze=next((a["independentTest"] for a in old.values() if isinstance(a,dict) and "independentTest" in a),{})
    pools=read(w,"integrated-archived-model-frontiers.jsonl.gz",link["pool_sha256"])
    records=read(w,"integrated-model-scope-evidence.jsonl.gz",link["scope_sha256"])
    # These are diagnostics only, remote workflow verifies the exact published SHA separately.
    by=defaultdict(Counter); unbound=Counter();acct=set()
    for r in pools:
        l=r["language"]
        by[l]["archival_groups_reviewed"]+=1
        by[l]["archival_member_scopes"]+=len(r["all_archived_scopes_retained"])
        by[l]["groups_with_at_least_one_named_first_component"]+=int(bool(r["proven_components"]))
        by[l]["groups_with_at_least_one_exact_frequency_scope"]+=int(bool(r["exact_frequency_scopes"]))
        by[l]["groups_without_archival_member"]+=int(not r["all_archived_scopes_retained"])
        by[l]["certified_complete_groups"]+=int(r["model_pool_closed"])
        for b in r["blockers"]:unbound[l,b]+=1
        before=len(acct);acct.update(r["all_archived_scopes_retained"])
        if len(acct)-before!=len(r["all_archived_scopes_retained"]):raise ValueError("duplicated archival group scope")
    if len(pools)!=audit["full_model_pools"] or len(records)!=audit["rows"] or len(acct)!=audit["old_active_model_scopes"]:
        raise ValueError("retained baseline census changed")
    portable=[r for r in records if r["scope"]=="et11:membership:9265"]
    portable_suspended=(len(portable)==1 and portable[0]["documented_model"]=="stage643:model:port:fr:native-suffix:capacity:-able" and portable[0]["frequency_F"] is None)
    if not portable_suspended:
        raise ValueError("French portable exact reading must not use mixed lexical frequency")
    result={
     "available_archive_groups_reviewed":len(pools),"working_first_formation_scopes":link["scopes_with_documented_first_component"],
     "experimental_working_models":f["models_screened"],"experimentally_scoped_outside_adverbs_separate":historic["new_experimental_proof_scopes"],
     "experimentally_scoped_outside_lexical_entries_total":historic["new_experimental_proof_scopes"]+more["new_experimental_proof_scopes"],
     "actual_archival_lexical_F_scopes":calc["scopes"],"archive_by_language":dict(by),
     "group_level_overlapping_blockers":[[l,b,n] for (l,b),n in sorted(unbound.items())],
     "current_observed_competition_states":f["state_counts"],
     "all_approved_frequency_sources_recovered_byte_locked":raw["raw_sources"]==23,
     "all_preserved_frequency_profiles_replayed":raw["profiles"],
     "approved_spelling_profiles_not_independent_semantic_labels":True,
     "exact_Stanza_official_mixed_source_reconstruction":st["byte_identical_to_locked_approved_file"],
     "subtitles_exact_historical_intermediate_sources":h["exact_intermediate_sources"]+g51["exact_historical_lookup_reproductions"],
     "development_routes_recovered_from_historical_family_labels":a51["scoped_development_old_label_routes"],
     "development_alias_routes_with_independent_historical_chain":p51["named_held_development_routes"],
     "additional_French_primary_or_serial_formation_scopes":s52["verified_french_parent_and_serial_scopes"],
     "additional_French_primary_or_serial_lexical_frequency_scopes":f52["verified_original_French_scopes"],
     "independent_numeric_mismatches":calc["mismatches"],
     "adjacent_spanish_subtitle_floor_strictly_orders_observed_challenger":valor["strictly_dominates_verified_external_scope"],
     "internal_review_candidates_in_unlabeled_packet":independent59["candidate_spellings"],
     "internal_review_candidate_assessments_uploaded":independent59["independent_review_finished"],
     "lexical_first_models_with_original_classical_participial_ancestor":p59["newly_documented_exact_current_scopes"],
     "lexical_BNC_floors_for_classically_verified_participial_branches":b59["joint_original_positive_POS_lower_bounds"],
     "documented_historical_audientia_external_reading_candidates":old59["exact_named_historical_external_scope"],
     "additional_archived_classical_prefix_histories":p60["exact_direct_historical_prefix_scopes"],
     "additional_verified_serial_histories_after_source_roles":p61["accepted_scope_deltas"]-1,
     "earlier_French_classical_source_roles_rechecked":p61["prior_French_classical_scopes_independently_screened"],
     "scoped_French_portable_mixed_frequency_suspended":portable_suspended,
     "additional_French_source_role_lexical_F_scopes":fr61["verified_original_French_scopes"],
     "additional_BNC_document_serial_lexical_F_scopes":en61["joint_original_positive_POS_lower_bounds"],
     "additional_Italian_original_predicate_lexical_F_scopes":it61["exact_scoped_Italian_original_predicate_lower_frequency_profiles"],
     "second_wave_serial_derivatives_with_corroboration":s62["scoped_serial_derivatives"],
     "second_wave_independent_prefix_scopes":p62["confirmed_distinct_scope_histories"],
     "English_frequency_only_blocker_heads_screened":b62["attempted_unique_normalized_lexical_heads"],
     "English_frequency_only_blocker_heads_recovered":b62["joint_original_positive_POS_lower_bounds"],
     "French_exact_current_readings_with_new_classical_chain":p63["new_exact_French_scope_histories"],
     "French_exact_classical_chain_lexical_F_scopes":f63["verified_original_French_scopes"],
     "Italian_frequency_only_scope_with_new_original_lexical_F":i63["exact_positive_lexical_lanes"],
     "verified_BNC_disjoint_additional_document_joins":d64["additional_reconciled_document_links"],
     "BNC_total_new_and_previous_anchored_documents":b64a["total_anchored_documents_with_exact_joins"],
     "BNC_disjoint_lexeme_floors_frequency_only_frontier":b64a["joint_original_positive_POS_lower_bounds"],
     "BNC_disjoint_lexeme_floors_broader_English_replay":b64b["joint_original_positive_POS_lower_bounds"],
     "first_models_from_recent_exact_publisher_prefix_cases":p64["exact_new_prefix_paths"],
     "recipient_scope_formation_paths_in_five_shared_numbered_ancestor_families":p66["verified_exact_current_recipient_scopes"],
     "recipient_scope_typed_F_intervals_in_shared_numbered_ancestor_families":f66["verified_original_French_scopes"]+i66["exact_positive_lexical_lanes"]+d66["exact_independent_source_PoS_lanes"],
     "touch_lineage_recipient_scope_histories":p67["new_exact_current_touch_lineage_scopes"],
     "exact_scoped_scribo_independent_prefix_histories":p68["exact_current_scopes"],
     "transitive_lookup_reused_cache_byte_equivalence":ca68["baseline_uncompressed_sha256"]==ca68["cached_uncompressed_sha256"],
     "direct_lookup_reused_cache_byte_equivalence":cd68["baseline_direct_candidate_sha256"]==cd68["reused_direct_candidate_sha256"],
     "extra_exact_lexical_scopes_sharing_known_pinned_classical_pivots":p69["exact_current_cross_recipient_pivot_scopes"],
     "extra_original_lexical_F_intervals_for_cross_recipient_pivots":sum((f69["verified_original_French_scopes"],
        d69["exact_independent_source_PoS_lanes"],r69["positive_exact_lexical_F_scopes"],b69["joint_original_positive_POS_lower_bounds"])),
     "natio_and_independent_inter_exact_current_histories":n70["scoped_unprefixed_natio_lineage"]+n70["scoped_independent_between_nations_lineage"],
     "natio_and_independent_inter_new_original_frequency_intervals":sum((
         f70["verified_original_French_scopes"],i70["exact_positive_lexical_lanes"],
         ed70["exact_independent_source_PoS_lanes"],r70["positive_exact_lexical_F_scopes"],
         e70["joint_original_positive_POS_lower_bounds"])),
     "exact_structura_and_independent_prefix_histories":s71["approved_archive_histories"],
     "exact_original_struct_lexical_frequency_intervals":sum((
         f71["verified_original_French_scopes"],i71["exact_positive_lexical_lanes"],
         ed71["exact_independent_source_PoS_lanes"],r71["positive_exact_lexical_F_scopes"],
         e71["joint_original_positive_POS_lower_bounds"])),
     "exact_named_ancient_parent_and_numbered_cohort_histories":s72["accepted_documented_archival_histories"],
     "original_lexical_frequency_intervals_for_historical_cohorts":sum((
         f72["verified_original_French_scopes"],i72["exact_positive_lexical_lanes"],
         g72["exact_independent_source_PoS_lanes"],e72["joint_original_positive_POS_lower_bounds"])),
     "earlier_committed_exact_lexical_F_intervals_preserved_or_refined":nr69["independently_classified_accounting"]["prior_F_preserved_or_tightened"],
     "touch_lineage_scoped_original_corpus_F":sum((f67["verified_original_French_scopes"],i67["exact_positive_lexical_lanes"],
        d67["exact_independent_source_PoS_lanes"],r67["positive_exact_lexical_F_scopes"],b67["joint_original_positive_POS_lower_bounds"])),
     "first_models_reopened_through_numbered_ancient_dictionary_ancestor_roles":p65["verified_numbered_ancestor_scopes"],
     "concedere_lineage_confirmed_scope_count_including_one_key_refinement":c65["confirmed_scoped_readings"],
     "scoped_original_frequency_new_sources_in_stage65":sum((e65["joint_original_positive_POS_lower_bounds"],
         f65["verified_original_French_scopes"],i65["exact_positive_lexical_lanes"],q65["exact_independent_source_PoS_lanes"])),
     "additional_French_Spanish_German_verified_original_PoS_scopes":q58["exact_independent_source_PoS_lanes"],
     "additional_Italian_nominal_subtitle_scope_profiles":it58["exact_scoped_Italian_original_noun_lower_frequency_profiles"],
     "BNC_verified_original_per_document_wordform_PoS_scopes":b57["joint_original_positive_POS_lower_bounds"],
     "BNC_documents_with_exact_independent_control_groups":b57["anchored_documents_with_all_independent_controls_equal"],
     "independently_reused_F_only_morphological_discovery_routes":r57["unchanged_explicit_dictionary_routes"],
     "historical_alias_routes_spelling_corrobated_in_old_owner_registry":own57["states"]["exact_prior_owner_display_spelling"],
     "French_con_classical_routes_with_conditional_competitive_proof":c57["typed_conditional_challengers"],
     "additional_French_original_donor_clause_models":f56["exact_first_branches_documented"],
     "additional_French_original_Corpus_POS_lanes":b56["verified_original_French_scopes"],
     "additional_English_shared_first_models":e55["exact_manually_reconciled_scopes"],
     "outside_Italian_proven_form_only_verbal_roles":f["italian_external_verb_form_only_routes_consumed"],
     "outside_WaC_conditional_attested_spelling_lead_bounds":sum(n for l,a,n in w55["states"] if a=="conditional_strict_noncompetition"),
     "german_ag_exact_historical_routes":de["proven_exact_lexical_routes"],
     "german_other_historical_prefix_scopes":de_prefix["documented_scopes"],
     "pfeifer_unbound_archive_loci_screened":pfeifer["german_scope_inventory"]["unbound_exact_article_scopes"],
     "pfeifer_expanded_distinct_heads_visited":pfeifer_expanded["fetched_priority_distinct_heads"],
     "pfeifer_expanded_exact_heads_verified":pfeifer_expanded["states"]["article_names_exact_head"],
     "pfeifer_verified_priority_derivatives":pfeifer_proof["scopes"]+pfeifer_suffix["scoped_formations"],
     "previously_orphaned_model_keys_restored":canonical["reconciled_model_scope_keys"],
     "public_tlfi_exact_word_POS_horizons":fr_routes["retrieval_outcomes"]["exact_head_and_POS_one_history"],
     "fr_tlfi_separately_verified_model_scopes":fr_models["documentary_history_scopes"],
     "pfeifer_exact_head_paragraphs":pfeifer_exact["subject_rows"],
     "pfeifer_serial_earliest_formation_scopes":pfeifer_serial["exact_scopes"],
     "vasmer_complete_source_articles":ru_routes["size_all_original_articles"],
     "vasmer_exact_archival_model_scopes":ru_proof["exact_russian_documentary_model_scopes"],
     "vasmer_scopes_with_lower_frequency_evidence":ru_freq["positive_exact_lexical_F_scopes"],
     "russian_independently_replayed_subtitle_noun_floors":ru_floors["scopes"],
     "italian_exact_Treccani_head_articles":treccani["outcomes"]["exact_current_publisher_article"],
     "italian_Treccani_model_chains":it_routes["exact_archival_Italian_formations"],
     "italian_lexical_frequency_scopes_from_current_publisher_lanes":it_freq["exact_positive_lexical_lanes"],
     "italian_independently_replayed_subtitle_noun_scopes":it_sub["confirmed_lexical_scopes"],
     "fr_tlfi_expanded_early_formative_scopes":fr_exp["exact_historically_proven_scope_count"],
     "fr_fully_screened_exact_public_history_slots":fr_full["full_current_head_cue_scan"],
     "italian_2018_full_title_context_frequency_floors":it_context["scoped_Italian_lexeme_frequency_floors"],
     "new_spanish_historical_nutritivo_scope":es_hist["proven_scopes"],
     "english_GCIDE_and_Latin_exact_first_formations":ge["exact_scopes"]+e53["exact_scopes"],
     "English_GCIDE_donor_roles_documented_entries":e53roles["exact_historical_entries_audited"],
     "spanish_DiCCA_exact_publisher_pages":sd["pages_retrieved"],
     "spanish_DiCCA_independent_current_reading_chain_scopes":sf["scopes"],
     "spanish_independently_validated_original_CORPES_pos_freq_scopes":sfq["scoped_CORPES_profiles"],
     "german_independently_validated_original_dlex_case_pos_freq_scopes":dfq["bounded_German_scopes"],
     "expanded_exact_Italian_Treccani_formation_scopes":im["scopes"],
     "expanded_Italian_exact_original_lexical_frequency_scopes":iff["exact_positive_lexical_lanes"],
     "Italian_old_constriction_and_restriction_scopes_with_verified_models":ip["model_scopes"],
     "costrittivo_named_F_ceiling":local["F"][1],
     "shared_classical_initial_scope_proposals":c49["available_proposed_reconciliation_routes"],
     "shared_classical_exact_native_formation_scopes":p49["model_scopes"],
     "additional_shared_classical_POS_frequency_scopes_by_language":{
        "de":d49["bounded_German_scopes"],"fr":f49["verified_original_French_scopes"],"it":i49["exact_positive_lexical_lanes"]},
     "expanded_French_TLFi_classical_first_formations":f48["exact_recognized_French_current_scopes"],
     "expanded_French_original_lexical_approved_IPM_profiles":ff48["verified_original_French_scopes"],
     "complete_attempted_live_Treccani_archive_heads":ipub["priority_heads_attempted"],
     "complete_live_Treccani_exact_current_head_history_lookups":ipub["outcomes"]["exact_current_publisher_article"],
     "bnc_English_exact_document_lexical_frequency_floors":gb["english_lexeme_lower_bounds"]+bq["later_English_lexeme_positive_doc_floors"]+b51["later_English_lexeme_positive_doc_floors"]+b53["later_English_lexeme_positive_doc_floors"],
     "bnc_exact_original_lexical_bags":gb["exact_document_lexical_bags"],
     "all_direct_and_recursive_documentary_word_routes":gx["all_explicit_discovery_routes"],
     "native_or_classical_graph_only_routes":gx["discovery_by_gate"]["only_in_recursive_or_classical_alias_scan"],
     "all_observed_outside_candidate_routes_with_spelling_bound":gx_f["outside_archival_candidate_rows"],
     "outside_routes_proven_noncompetitive_for_current_model_floor":gx_f["strict_noncompetitive_leads"]+f["original_french_book_newly_noncompetitive_spelling_scope_routes"],
     "outside_French_literal_original_book_caps":fb54["counts"]["exact_original_book_cap"],
     "outside_French_original_book_additional_strict_bounds":f["original_french_book_newly_noncompetitive_spelling_scope_routes"],
     "outside_French_and_Italian_unbound_WaC_raw_positive_heads":sum(v["numbers"]["positive_original_raw_lemma_record"] for v in wb54["covered_language_cases"].values()),
     "outside_frequency_questions_resolvable_after_one_source_category":q54["categories_of_unresolved_questions"]["working_observed_group_single_category_suffices"],
     "production_changed":False,"globally_certified_representatives":audit["globally_certified_representatives"],
     "formal_acceptance":{
       "archive_retention":audit["scope_retention_audit"],
       "formula_checks_passed_on_current_available_lanes":calc["mismatches"]==0,
       "finite_candidate_inventory_globally_complete":False,
       "approved_independent_test_available":bool(freeze.get("authorized") and freeze.get("certifiedGroups")),
       "archival_unresolved_traces_retained":True,"stage_completion_claim_permitted":False,
       "reason":"Evidence distinguishes confirmed arithmetic, archive coverage, and scoped research ranking. No approved global model census or independent scientific test."}}
    (w/"stage643-current-acceptance-readiness.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in result.items() if k not in ("archive_by_language","group_level_overlapping_blockers")},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--repo",type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)

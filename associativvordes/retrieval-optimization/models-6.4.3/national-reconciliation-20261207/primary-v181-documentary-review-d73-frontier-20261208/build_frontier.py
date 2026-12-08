"""Reproduce the exact-key, read-only D72 research prioritization."""
import collections, gzip, hashlib, json, pathlib, sys
import validator as v

CATEGORIES = {
    'model_registry': """model_anchor_unverified exact_formation_no_verified_model
    held_no_verified_current_anchor exact_meaning_early_donor_no_model
    exact_legal_usage_no_existing_model no_verified_model_id analogy_documented_no_exact_model
    adjectival_first_formative_no_model_anchor documented_prae_model_gap documented_marine_etymon_model_conflict
    exact_diminutive_without_existing_model older_dictionary_donor_route_model_conflict
    dutch_donor_documented_no_existing_model nautical_germanic_exact_no_existing_model
    independent_greek_branch_no_model_anchor""",
    'sense_conflict': """archived_gloss_false_without_identity_exception proven_counterexample_to_combined_gloss
    scope_taxonomy_conflict exact_species_confirmed_archived_taxonomy_conflict
    malformed_scope_not_repaired_without_evidence archived_legal_scope_contradicted
    scope_gloss_contradicted counterexample_to_archived_grammar_requirement""",
    'exact_attestation': """nonmatching_software_usage only_metaphorical_verbal_evidence
    archived_sense_not_verified strict_two_part_sense_not_verified pos_unverified
    commercial_sale_sense_not_separated real_installation_verb_exact_sale_missing
    scope_unverified no_exact_scope_attestation taxonomic_scope_unverified only_same_source_dictionary_witness
    broader_gloss_unverified archived_generic_sense_not_verified generic_software_unverified""",
    'formation_or_form': """sense_specific_origin_missing direct_recipient_first_formative_unverified
    contemporary_glossary_proves_clipping_not_boundary return_loan_formation_boundary_unverified
    modern_sense_proven_exact_route_unconfirmed exact_positive_gloss_negative_anchor_invalid
    earlier_formative_needs_reconciliation deformed_candidate origin_qualified
    specialist_historical_article_retains_uncertain_etymon standalone_origin_qualified
    standalone_attested_but_etymon_unproved exact_term_origin_unconfirmed
    textile_use_confirmed_toponym_uncertain deformed_route_not_approved""",
}
ORDER = ('sense_conflict','model_registry','formation_or_form','exact_attestation')
ALLOWED_GENERIC = {'review_pending','held_not_counted'}
def encode(rows):
    return ''.join(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',',':'))+'\n'
                   for x in rows).encode()
def main(queue, d1, d2, extension, pointer, output):
    paths = (queue,d1,d2,extension,pointer)
    checks = [hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest() for f in paths]
    assert checks == ['b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
                      '817a65cfeb909bda065ee56bd06327edbde6071f66cfb7607b44a14170411025',
                      'd8f4dee1000593346933e47abd4edc6028f688a4e5de90a4c509a15963393fc5',
                      'a51086fecb39c1990636e9109b937d803994e71a9e84783cc4acd39a8e80f6d5',
                      '41c16c90ac356f712982946064fd46d99bc09823d0f4fa5369a4bb1691e4f886']
    original = {v.indexkey(x): x for x in v.load(queue)}
    done = {v.indexkey(x) for f in (d1,d2,extension) for x in v.load(f)
            if f != d2 or x.get('research_status') == 'documented_model_reference'}
    pointers = v.load(pointer); ptrs = {v.indexkey(x):x for x in pointers}
    assert len(original) == 551 and len(done) == 480 and done <= original.keys()
    assert len(pointers) == len(ptrs) == 71 and original.keys() - done == ptrs.keys()
    mapper = {status: kind for kind, statuses in CATEGORIES.items() for status in statuses.split()}
    counts = collections.Counter()
    result = []
    for key, row in sorted(ptrs.items(), key=lambda item:(item[1]['language'],item[1]['reference'],item[0][0],item[0][1],item[0][2][1],item[0][2][2])):
        statuses = {p['status'] for p in row['previous_reviews']}
        unmatched = statuses - mapper.keys() - ALLOWED_GENERIC
        if unmatched: raise ValueError(f'Unmapped statuses: {unmatched}')
        buckets = {mapper[s] for s in statuses if s in mapper}
        if 'model_registry' in buckets and 'formation_or_form' in buckets:
            priority = 'formation_or_form'
        else:
            priority = next((p for p in ORDER if p in buckets),None)
        priority = priority or ('read_generic_review' if statuses else 'no_indexed_review')
        counts[priority] += 1
        result.append(dict(row,blocking_signals=sorted(buckets),next_lane=priority))
    out = pathlib.Path(output); out.mkdir(exist_ok=False)
    payload = encode(result)
    (out/'frontier.jsonl.gz').write_bytes(gzip.compress(payload, mtime=0))
    (out/'receipt.json').write_bytes(encode([dict(canonical_changes=False,documented=len(done),
        residual=len(result),frontier_sha256=hashlib.sha256(payload).hexdigest(),
        inputs_sha256=checks,by_next_lane=dict(counts),
        by_language=dict(collections.Counter(r['language'] for r in result)))]))
if __name__ == '__main__': main(*sys.argv[1:])

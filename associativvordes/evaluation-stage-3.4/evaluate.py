"""Language-independent scoped evaluation and explicit availability accounting."""
import argparse
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path
import sys
import unicodedata

from artifacts import atomic
from capture import make_workload
from inputs import HERE, LANGUAGES, MODES, SCHEMA, canonical, digest, read, resolve_prediction_key, source_inputs, unique

sys.path.insert(0, str(HERE.parent / 'evaluation-stage-3.3'))
import reference as ref
from methodology import check_trace
from materialized import audit as materialized_audit

DIMENSIONS = ('sense', 'head', 'correspondence', 'morphology', 'etymology', 'model',
              'representative', 'family_structure', 'provenance', 'uncertainty')
STAGES = {'membership': 'confirmation', 'candidate': 'retrieval'}


def nfc(word):
    return unicodedata.normalize('NFC', word).lower()


def validate(data, queries, mode):
    if mode not in MODES or data['schema'] != SCHEMA or data['mode'] != mode:
        raise ValueError('incompatible or closed mode')
    algorithm = data['algorithm']
    if not all(isinstance(algorithm.get(key), str) and algorithm[key] for key in ('id', 'version')):
        raise ValueError('algorithm identity/version required')
    if not isinstance(algorithm['configuration'], dict):
        raise ValueError('algorithm configuration must be an object')
    capabilities = data['capabilities']
    if any(type(value) is not bool for value in capabilities.values()):
        raise ValueError('invalid capability value')
    captured = unique(data['queries'])
    if not captured.keys() <= queries.keys():
        raise ValueError('query outside evaluation split')
    if capabilities.get('candidate_carrier') and captured.keys() != queries.keys():
        raise ValueError('query missing; emit technical_failure as appropriate')
    for row in captured.values():
        if row['status'] not in {'completed', 'technical_failure', 'incomplete'}:
            raise ValueError('invalid query status')
        if row['status'] == 'technical_failure' and row['candidates']:
            raise ValueError('failure with candidate claims')
        if any(not isinstance(candidate['word'], str) or not candidate['word'] for candidate in row['candidates']):
            raise ValueError('candidate word required')
    scoped = data['scoped_predictions']
    if scoped and not capabilities.get('membership'):
        raise ValueError('scoped results conflict with capability')
    for row in scoped:
        if any(not isinstance(row.get(field), str) or not row[field] for field in ('family_id', 'language', 'lexeme_id', 'sense_id')):
            raise ValueError('scoped assertions require family, language, lexeme and sense IDs')
        if row['language'] not in LANGUAGES or row['status'] not in ref.PRED:
            raise ValueError('invalid scoped assertion')
        if row['status'] == 'confirmed' and not isinstance(row.get('evidence', []), list):
            raise ValueError('invalid evidence container')
    return captured


def scope_index(scoped, aliases):
    index = {}
    for row in scoped:
        key = resolve_prediction_key(row, aliases)
        previous = index.get(key)
        if previous and previous['status'] != row['status']:
            raise ValueError('contradictory answers for the same scoped assertion')
        if previous:
            previous['paths'].append(row)
        else:
            index[key] = {'status': row['status'], 'paths': [row]}
    return index


def summarize(rows, supported):
    known = [row for row in rows if row['label'] == 'confirmed']
    hits = sum(row['carrier_found'] is True for row in known)
    found = sum(row['carrier_found'] is True for row in rows)
    negative = [row for row in rows if row['label'] == 'rejected']
    return {
        'observations': len(rows),
        'labels': dict(Counter(row['label'] for row in rows)),
        'carrier_found': found,
        'working_carrier_match_rate': ref.div(found, len(rows)) if any(r['carrier_found'] is not None for r in rows) else None,
        'known_positive_carrier_hits': hits,
        'known_positive_carrier_recall': ref.div(hits, len(known)) if any(r['carrier_found'] is not None for r in rows) else None,
        'negative_scope_carrier_hits': sum(row['carrier_found'] is True for row in negative),
        'membership': ref.membership(rows) if supported else None,
        'membership_status': 'conditional_on_scoped_labels' if supported else 'unavailable_scope_missing',
        'technical_failure': sum(row['query_status'] == 'technical_failure' for row in rows),
    }


def assess(cases, queries, captured, data, aliases):
    by_scope = scope_index(data['scoped_predictions'], aliases)
    seen = set()
    indexed = {qid: defaultdict(list) for qid in queries}
    for qid, query in captured.items():
        for candidate in query['candidates']:
            indexed[qid][nfc(candidate['word'])].append(candidate)
    rows = []
    errors = []
    aligned_keys = set()
    analyzed = defaultdict(list)
    for case in cases.values():
        key = resolve_prediction_key(case, {})
        duplicate_key = (case['tier'], key)
        if key[-1] and duplicate_key in seen:
            raise ValueError('duplicate independently scoped label within tier')
        seen.add(duplicate_key)
        matches = indexed[case['query_id']].get(nfc(case['lemma']), [])
        query = captured.get(case['query_id'], {})
        match = by_scope.get(key) if key[-1] else None
        if match:
            aligned_keys.add(key)
        pred = match['status'] if match else ('technical_failure' if query.get('status') == 'technical_failure' else 'not_emitted')
        found = bool(matches) if data['capabilities'].get('candidate_carrier') else None
        row = {**{field: case[field] for field in ('id', 'family_id', 'query_id', 'language', 'lexeme_id', 'sense_id',
                     'lemma', 'label', 'tier', 'element_kind', 'classes')},
               'carrier_found': found, 'prediction': pred,
               'query_status': query.get('status', 'unsupported'),
               'routed_family_ids': sorted({c['family_id'] for c in matches if c.get('family_id')}),
               'group_id': case.get('group_id')}
        # No multiplication of linguistic facts by multiple proof paths or label tiers.
        rows.append(row)
        failure = None
        if row['label'] == 'confirmed' and found is False:
            failure = 'technical_candidate_failure' if row['query_status'] == 'technical_failure' else 'known_positive_carrier_not_retrieved'
        if data['capabilities'].get('membership') and row['label'] in ref.KNOWN:
            if pred == 'confirmed' and row['label'] == 'rejected':
                failure = 'false_membership'
            elif pred != 'confirmed' and row['label'] == 'confirmed' and failure is None:
                failure = 'wrong_explicit_exclusion' if pred == 'rejected' else 'membership_not_confirmed'
        if failure:
            errors.append(error_entry(row, case, data, failure, query.get('diagnostics')))
        if not match:
            continue
        for dim, alternative in case.get('analyses', {}).items():
            if dim not in DIMENSIONS:
                raise ValueError('unrecognized analysis dimension')
            actual = [path.get('analyses', {}).get(dim) for path in match['paths']]
            scores = [ref.alternative_analysis(item, alternative['alternatives'],
                                               exhaustive=alternative.get('exhaustive', False)) for item in actual]
            best = next((item for item in scores if item['exact'] is True), scores[0])
            analyzed[dim].append({'id': case['id'], **best})
            if best['exact'] is False:
                errors.append(error_entry(row, case, data, f'{dim}_{best["status"]}', best))

    review = [{'scope': key, 'paths': len(value['paths']), 'status': value['status']}
              for key, value in sorted(by_scope.items()) if key not in aligned_keys]
    unsupported = [row for row in data['scoped_predictions'] if row['status'] == 'confirmed' and not row.get('evidence')]
    return rows, errors, review, dict(analyzed), len(unsupported)


def error_entry(row, case, data, kind, details):
    return {**row, 'experiment_algorithm': data['algorithm'], 'class': kind,
            'stage': STAGES['candidate'] if 'carrier' in kind or 'candidate' in kind else STAGES['membership'],
            'expected': case['label'], 'actual': row['prediction'] if 'membership' in kind or 'exclusion' in kind else row['query_status'],
            'evidence': case['evidence'], 'diagnostics': details, 'cause_status': 'not_established',
            'cause_hypothesis': 'check routing/completeness before inferring absence' if 'carrier' in kind else None}


def strata(rows, field, supported):
    groups = defaultdict(list)
    for row in rows:
        groups[row.get(field) or 'unknown'].append(row)
    return {str(key): summarize(items, supported) for key, items in sorted(groups.items())}


def scoped_discovery(cases, queries, captured, aliases, enabled):
    if not enabled:
        return None
    known = {resolve_prediction_key(row, {}) for row in cases.values()
             if row['label'] == 'confirmed'}
    target_ids = {key: digest(canonical(key)) for key in known}
    channels = defaultdict(set)
    expected_languages = {query['language'] for query in queries.values()}
    for qid, result in captured.items():
        query = queries[qid]
        for row in result['candidates']:
            if not row.get('sense_id') or not row.get('lexeme_id'):
                continue
            key = resolve_prediction_key({**row, 'family_id': query['family_id'],
                                          'language': query['language']}, aliases)
            channels[row.get('channel') or 'unspecified'].add(digest(canonical(key)))
    return {**ref.candidate_channels(list(target_ids.values()), channels),
            'languages': sorted(expected_languages)}


def arithmetic(data):
    cases = {item['id']: item for item in data.get('arithmetic', [])}
    comparison = []
    for name in ['methodology-A-P-1', 'methodology-A-P-2']:
        item = cases.get(name)
        comparison.append({'id': name, 'expected': {'A': 75, 'P': 45},
                           'actual': item and {'A': item['A'], 'P': item['P']},
                           'match': None if not item else ref.machine_close(item['A'], 75) and ref.machine_close(item['P'], 45)})
    return comparison


def frequency_scores(source_rows, profiles, source_map, cases):
    current = {r['id']: r['profile'] for r in profiles}
    pairs = []
    intervals = []
    interval_undercoverage = 0
    checked = []
    for row in source_rows:
        profile = current.get(row['case_id'])
        source_id = source_map.get(row['source_id'])
        if not profile or not source_id:
            continue
        category = profile['category_breakdown'].get(row['category'], {})
        ids = category.get('source_ids', [])
        matches = [index for index, identity in enumerate(ids) if identity == source_id] if ids else []
        if len(matches) != 1:
            continue
        index = matches[0]
        a, b = row.get('ipm_min'), row.get('ipm_max')
        predicted = category['ipm_values'][index]
        expected = float(a) if a is not None and b is not None and a == b else None
        pairs.append((expected, predicted))
        actual_interval = category['ipm_intervals'][index]
        for_comparison = (actual_interval['min'], actual_interval['max']) if actual_interval else None
        comparison = ref.interval_comparison((float(a), float(b)) if a is not None and b is not None else None, for_comparison)
        intervals.append(comparison['status'])
        interval_undercoverage += comparison.get('covers_reference') is False
        if expected is not None and (predicted is None or not isclose(expected, predicted, rel_tol=1e-12, abs_tol=1e-12)):
            checked.append({'case_id': row['case_id'], 'source_id': row['source_id'],
                            'reference_ipm': expected, 'actual_ipm': predicted, 'scope': row['scope']})
    f_differences = []
    f_intervals = []
    for cid, profile in current.items():
        bounds = cases[cid].get('literal_F_reference')
        if not bounds:
            continue
        lo, hi = bounds
        f_differences.append((float(lo) if lo is not None and lo == hi else None, profile['frequency_score']))
        interval = profile['frequency_interval']
        f_intervals.append(ref.interval_comparison(bounds, (interval['min'], interval['max'])))
    return {'literal_F': ref.numeric_errors(f_differences),
            'literal_F_intervals': {'observations': len(f_intervals),
                'status': dict(Counter(row['status'] for row in f_intervals)),
                'undercoverage': sum(row.get('undercoverage_width', 0) > 1e-10 for row in f_intervals)},
            'literal_IPM': ref.numeric_errors(pairs), 'interval_status': dict(Counter(intervals)), 'interval_undercoverage': interval_undercoverage,
            'literal_discrepancies': checked, 'locked_source_observations': len(source_rows),
            'scope': 'literal_form; no sense attribution'}


def evaluate(mode, projection, annotation, predicted, aliases=None):
    queries, cases, relations, freq = source_inputs(mode, projection, annotation)
    captured = validate(predicted, queries, mode)
    if predicted.get('workload_sha256') != digest(canonical(make_workload(queries, cases, freq))):
        raise ValueError('prediction workload differs from the locked evaluation workload')
    supported = predicted['capabilities'].get('membership', False)
    results, errors, review, analyses, missing_proof = assess(cases, queries, captured, predicted, aliases or {})
    sections = {}
    for name in sorted({row['tier'] for row in results}):
        tier = [row for row in results if row['tier'] == name]
        sections[name] = {'micro': summarize(tier, supported),
                          'by_language': strata(tier, 'language', supported),
                          'by_family': strata(tier, 'family_id', supported),
                          'by_element_kind': strata(tier, 'element_kind', supported)}
        family_results = sections[name]['by_family']
        sums = {fid: item['membership']['known_inclusion'] for fid, item in family_results.items()} if supported else {}
        sections[name]['macro_family'] = ref.macro_scores(sums) if sums else None
        sections[name]['macro_carrier_recall'] = ref.macro_scores(
            {fid: {'recall': item['known_positive_carrier_recall']} for fid, item in family_results.items()}, keys=('recall',))
    discovery = scoped_discovery(cases, queries, captured, aliases or {}, predicted['capabilities'].get('candidate_scoped'))
    calc = arithmetic(predicted)
    freq_result = frequency_scores(freq, predicted.get('profiles', []), read(HERE/'source-map.json'), cases)
    config = read(HERE.parent/'evaluation-stage-3.3/evaluation-config.json')
    methodology = check_trace(predicted.get('methodology_trace', {}))
    gates = {gate['id']: 'unassessed' for gate in config['hard_gates']}
    if any(row['match'] is False for row in calc):
        gates['G05'] = 'failed'
    failed_checks = {row['check'] for row in methodology if row['status'] == 'failed'}
    for gate, checks in {
        'G02': {'confirmed_retention'}, 'G04': {'unique_models', 'representative_choice', 'ranking', 'search_stopping'},
        'G05': {'frequency_oracle'}, 'G08': {'control_languages'}, 'G09': {'no_arbitrary_family_cap', 'approximate_search'},
    }.items():
        if failed_checks & checks:
            gates[gate] = 'failed'
    if missing_proof:
        gates['G10'] = 'failed'
    gates['G06'] = 'blocked_independent_sample_unavailable'
    catalog = read(HERE.parent/'evaluation-stage-3.3/metric-catalog.json')
    metric_status = {metric['id']: {'status': 'unavailable', 'value': None,
        'reason': 'missing aligned target, trace or independently adjudicated frame'}
        for component in catalog['components'] for metric in component['metrics']}
    values = {
        '09.01': ('carrier_only', {n: s['micro']['known_positive_carrier_recall'] for n, s in sections.items()}),
        '09.06': ('measured', sum(row.get('count', 0) for row in captured.values())),
        '09.09': ('carrier_only', sum(e['class'] == 'known_positive_carrier_not_retrieved' for e in errors)),
        '11.03': ('measured', {n: s['micro']['labels'] for n, s in sections.items()}),
        '15.02': ('literal_only', freq_result['literal_IPM']),
        '16.02': ('arithmetic_only', calc),
        '15.07': ('literal_only', freq_result['literal_F']),
        '15.08': ('literal_only', freq_result['literal_F_intervals']),
        '15.04': ('literal_observation_bounds_only', {'compared': freq_result['interval_status'], 'undercoverage': freq_result['interval_undercoverage']}),
        '20.04': ('blocked', {'independent_test_accessed': False, 'certified_independent_groups': 0}),
    }
    if discovery is not None:
        values['09.01'] = ('known_scoped_positive', discovery['union_recall'])
        values['09.05'] = ('known_scoped_positive', discovery)
    if supported:
        for mid in ('11.01', '11.02', '11.04'):
            values[mid] = ('conditional_open_frame', {n: s['micro']['membership'] for n, s in sections.items()})
    for key, (status, value) in values.items():
        if key in {'15.02', '15.04'} and not freq_result['literal_IPM']['comparable']:
            continue
        if key in {'15.07', '15.08'} and not freq_result['literal_F_intervals']['observations']:
            continue
        if key == '16.02' and not any(row['actual'] is not None for row in calc):
            continue
        metric_status[key] = {'status': status, 'value': value}
    return {'schema': SCHEMA, 'mode': mode, 'algorithm': predicted['algorithm'],
            'input_lock_sha256': digest((HERE/'input-lock.json').read_bytes()),
            'prediction_sha256': digest(canonical(predicted)), 'workload_sha256': predicted.get('workload_sha256'),
            'query_status': dict(Counter(q['status'] for q in captured.values())),
            'sections': sections, 'observations': results, 'review_queue': review,
            'outside_labeled_frame': len(review),
            'frame_output_coverage': {'reviewed_predictions': sum(row['prediction'] == 'confirmed' and row['label'] in ref.KNOWN for row in results),
                                      'outside_scope_assertions': sum(row['status'] == 'confirmed' for row in review)},
            'errors': errors,
            'error_strata': {lang: dict(Counter(e['class'] for e in errors if e['language'] == lang)) for lang in LANGUAGES},
            'error_counts': dict(Counter(e['class'] for e in errors)),
            'arithmetic': calc, 'frequency': freq_result, 'available_relation_questions': len(relations),
            'analyses': analyses, 'scoped_discovery': discovery, 'methodology_checks': methodology, 'criteria': gates, 'quantitative_approval': config['approval'],
            'catalog_coverage': metric_status,
            'materialized_route_controls': materialized_audit() if mode == 'development' and predicted['algorithm']['id'] == 'production-v5-v4' else None,
            'decision': 'block' if 'failed' in gates.values() else 'needs_research',
            'statistical_scope': {'independent_groups': 0, 'probability_inference': None,
                                  'reason': 'nonrandom source nonresponse and no independent adjudication'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=MODES)
    parser.add_argument('projection', type=Path)
    parser.add_argument('predictions', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('--annotations', type=Path)
    args = parser.parse_args()
    atomic(args.report, canonical(evaluate(args.mode, args.projection, args.annotations, read(args.predictions))))


if __name__ == '__main__':
    main()

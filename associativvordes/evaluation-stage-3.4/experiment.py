"""Batch runs, immutable registry, and paired comparison on one frozen frame."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import platform
from pathlib import Path
import re
import sys

from artifacts import atomic
from capture import capture
from evaluate import evaluate, ref
from comparisons import paired_statistics
from inputs import MODES, canonical, digest, read, unique


def compare(left, right):
    lock_fields = ('schema', 'mode', 'input_lock_sha256', 'workload_sha256')
    mismatches = [field for field in lock_fields if not left.get(field) or left.get(field) != right.get(field)]
    if mismatches:
        return {'comparable': False, 'different_inputs': mismatches, 'decision': 'needs_research'}
    a = unique(left['observations'])
    b = unique(right['observations'])
    if a.keys() != b.keys():
        raise ValueError('evaluation frame changed')
    transitions = []
    group_counts = defaultdict(Counter)
    per_language = defaultdict(Counter)
    for identity, origin in a.items():
        new = b[identity]
        for field in ('label', 'family_id', 'language', 'sense_id', 'tier', 'group_id'):
            if origin[field] != new[field]:
                raise ValueError(f'inconsistent paired data: {field}')
        label = origin['label']
        pa = origin['prediction']
        pb = new['prediction']
        ca = origin['carrier_found']
        cb = new['carrier_found']
        if (pa, ca) == (pb, cb):
            continue
        change = {'id': identity, 'family': origin['family_id'], 'language': origin['language'],
                  'label': label, 'membership_before': pa, 'membership_after': pb,
                  'carrier_before': ca, 'carrier_after': cb, 'element_kind': origin['element_kind'],
                  'classes': origin['classes']}
        transitions.append(change)
        if label == 'confirmed' and ca is not None and cb is not None and ca != cb:
            bucket = 'gained' if cb else 'lost'
            group_counts[origin['group_id'] or origin['family_id']][bucket] += 1
            per_language[origin['language']][bucket] += 1
    by_tier = {}
    for tier in sorted(left['sections'].keys() & right['sections'].keys()):
        lm = left['sections'][tier]['micro']
        rm = right['sections'][tier]['micro']
        by_tier[tier] = {'before': lm, 'after': rm, 'delta': {
            key: rm[key] - lm[key] if lm.get(key) is not None and rm.get(key) is not None else None
            for key in ('known_positive_carrier_recall', 'working_carrier_match_rate')}}
        if lm.get('membership') and rm.get('membership'):
            m1, m2 = lm['membership']['known_inclusion'], rm['membership']['known_inclusion']
            by_tier[tier]['membership_delta'] = {key: m2[key]-m1[key] if m1[key] is not None and m2[key] is not None else None
                                                   for key in ('precision', 'recall', 'F1')}
    fail = any(value == 'failed' for value in right['criteria'].values())
    group_deltas = {key: value['gained'] - value['lost'] for key, value in group_counts.items()}
    stats = paired_statistics(group_deltas)
    class_changes = Counter((str(code), row['label']) for row in transitions for code in row['classes'])
    hard_changes = [key for key, value in right['criteria'].items()
                    if value == 'failed' and left['criteria'].get(key) != 'failed']
    regression = any(item['label'] == 'confirmed' and
                     (item['membership_before'] == 'confirmed' and item['membership_after'] != 'confirmed')
                     for item in transitions)
    return {'comparable': True, 'changes': transitions, 'tiers': by_tier, 'by_language': per_language,
            'paired_group_transition_counts': group_counts, 'sampling_ci': None, 'p_value': None,
            'statistical_comparison': stats,
            'by_class': [{'class': key[0], 'label': key[1], 'transitions': count} for key, count in sorted(class_changes.items())],
            'new_hard_failures': hard_changes,
            'statistical_status': 'descriptive_nonindependent_working_frame', 'has_hard_failure': fail,
            'known_confirmed_regression': regression,
            'decision': 'block' if fail or regression else 'needs_research'}


def performance(raw):
    queries = raw['query_ms']
    return {'queries': len(queries), 'latency_ms': {f'p{int(q*100)}': ref.quantile_nearest_rank(queries, q)
        for q in (.5, .95, .99)}, 'max_rss_kib': raw['max_rss_kib'], 'requests': raw['requests'],
        'bytes': raw['bytes'], 'wall_seconds': raw['wall_seconds'], 'runtime': raw['runtime'],
        'platform': raw['platform'], 'arch': raw['arch'], 'sampler': 'fresh loader per query, shared OS cache uncontrolled'}


def experiment(entry, registry):
    for key in ('id', 'mode', 'hypothesis'):
        if not entry.get(key):
            raise ValueError(f'registration requires {key}')
    identity = entry['id']
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', identity):
        raise ValueError('invalid run ID')
    mode = entry['mode']
    if mode not in MODES:
        raise ValueError('test operation is not available in the working evaluator')
    folder = registry / identity
    spec = folder / 'registration.json'
    atomic(spec, canonical(entry))
    report_path = folder / 'report.json'
    manifest_path = folder / 'manifest.json'
    if manifest_path.exists():
        receipt = read(manifest_path)
        if (receipt['registration_sha256'] != digest(spec.read_bytes()) or receipt['report_sha256'] != digest(report_path.read_bytes())
                or receipt['predictions_sha256'] != digest((folder / 'predictions.json').read_bytes())):
            raise ValueError('modified experiment result')
        return receipt
    projection = Path(entry['projection'])
    annotations = Path(entry['annotations']) if entry.get('annotations') else None
    prediction_file = folder / 'predictions.json'
    if entry.get('predictions'):
        atomic(prediction_file, Path(entry['predictions']).read_bytes())
    elif not prediction_file.exists() or not prediction_file.with_suffix('.performance.json').exists():
        capture(mode, projection, annotations, prediction_file, registry / 'capture-cache')
    predictions = read(prediction_file)
    data = evaluate(mode, projection, annotations, predictions)
    atomic(report_path, canonical(data))
    raw_performance = prediction_file.with_suffix('.performance.json')
    result = {
        'experiment_id': identity, 'timestamp': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'algorithm': data['algorithm'], 'algorithm_source_sha': predictions.get('source_sha'),
        'evaluation_sha': entry.get('evaluation_sha'), 'mode': mode, 'environment': {'python': platform.python_version()},
        'registration_sha256': digest(spec.read_bytes()), 'report_sha256': digest(report_path.read_bytes()),
        'predictions_sha256': digest(prediction_file.read_bytes()), 'inputs_sha256': data['input_lock_sha256'],
        'workload_sha256': data['workload_sha256'], 'hypothesis': entry['hypothesis'],
        'change_from_prior': entry.get('change_from_prior'), 'criteria': data['criteria'],
        'performance': performance(read(raw_performance)) if raw_performance.exists() else None,
        'errors': data['error_counts'], 'decision': data['decision']}
    if entry.get('compare_to'):
        previous = entry['compare_to']
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', previous) or previous == identity:
            raise ValueError('invalid previous run ID')
        comparison = compare(read(registry / previous / 'report.json'), data)
        atomic(folder / 'comparison.json', canonical(comparison))
        result['comparison_sha256'] = digest((folder / 'comparison.json').read_bytes())
        result['decision'] = comparison['decision']
    atomic(manifest_path, canonical(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    batch = actions.add_parser('run')
    batch.add_argument('batch', type=Path)
    batch.add_argument('registry', type=Path)
    pair = actions.add_parser('compare')
    pair.add_argument('left', type=Path)
    pair.add_argument('right', type=Path)
    args = parser.parse_args()
    if args.action == 'run':
        entries = unique(read(args.batch))
        for entry in entries.values():
            sys.stdout.buffer.write(canonical(experiment(entry, args.registry)))
    else:
        sys.stdout.buffer.write(canonical(compare(read(args.left), read(args.right))))


if __name__ == '__main__':
    main()

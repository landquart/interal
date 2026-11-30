"""Generate predictions independently of labels and lock capture provenance."""
import argparse
from collections import defaultdict
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

from artifacts import atomic, checkpoint
from inputs import HERE, MODES, SCHEMA, canonical, digest, read, source_inputs

RUNTIME = HERE.parents[1]
ARITHMETIC = [
    dict(id='methodology-A-P-1', directness=75, field_relatedness=100, domain_shift=25, frequency_score=60),
    dict(id='methodology-A-P-2', directness=75, field_relatedness=0, domain_shift=100, frequency_score=60),
]


def make_workload(queries, cases, frequency):
    observe = defaultdict(set)
    for row in cases.values():
        observe[row['query_id']].add(row['lemma'])
    profile_ids = sorted({row['case_id'] for row in frequency})
    return {
        'queries': [{**query, 'observe': sorted(observe[qid])} for qid, query in sorted(queries.items())],
        'frequency': [{'id': cid, 'language': cases[cid]['language'], 'word': cases[cid]['lemma']} for cid in profile_ids],
        'arithmetic': ARITHMETIC,
    }


def capture(mode, projection, annotations, output, cache):
    lock = read(HERE / 'input-lock.json')
    for name, sha in lock['production_manifests'].items():
        if digest((RUNTIME / 'associativvordes' / name).read_bytes()) != sha:
            raise ValueError(f'baseline asset differs: {name}')
    repo = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=RUNTIME, text=True).strip()
    # Audit commits may add files. Verify the production paths against the pinned
    # stage 3.3 base, which inherited the exact deployment bytes.
    paths = ['associativvordes/js', 'associativvordes/family-index-v5', 'associativvordes/search-index',
             'associativvordes/frequency lists', 'shared']
    base = lock['stage33_sha']
    for path in paths:
        cmd = ['git', 'rev-parse', f'{base}:{path}', f'HEAD:{path}']
        a, b = subprocess.check_output(cmd, cwd=RUNTIME, text=True).splitlines()
        if a != b:
            raise ValueError(f'baseline path differs from frozen Git tree: {path}')
    status = subprocess.check_output(['git', 'status', '--porcelain', '--', *paths], cwd=RUNTIME, text=True)
    if status:
        raise ValueError('baseline files have uncommitted changes')
    queries, cases, _, frequency = source_inputs(mode, projection, annotations)
    workload = make_workload(queries, cases, frequency)
    adapter_sha = digest((HERE / 'baseline.mjs').read_bytes())
    workload_sha = digest(canonical(workload))
    cache_key = digest(canonical([adapter_sha, workload_sha, lock]))
    cache_file = cache / f'{cache_key}.json' if cache else None
    existing = checkpoint(cache_file) if cache_file else None
    if existing is None:
        with tempfile.TemporaryDirectory() as folder:
            public = Path(folder) / 'workload.json'
            public.write_bytes(canonical(workload))
            started = perf_counter()
            import json
            existing = json.loads(subprocess.check_output(['node', str(HERE/'baseline.mjs'), str(RUNTIME), str(public)]))
            existing['performance']['wall_seconds'] = perf_counter() - started
        existing['data_sha256'] = digest(canonical(existing['data']))
        if cache_file:
            atomic(cache_file, canonical(existing))
    data = existing['data']
    data.update(schema=SCHEMA, algorithm={'id': 'production-v5-v4', 'version': lock['production_sha'],
        'configuration': {'transport': 'local', 'model_calls': False, 'legacy_root_for_unknown_kind': True},
        'adapter_sha256': adapter_sha},
        mode=mode, workload_sha256=workload_sha,
        capabilities={'candidate_carrier': True, 'membership': False, 'frequency_literal': True,
                      'arithmetic': True}, scoped_predictions=[], source_sha=repo)
    atomic(output, canonical(data))
    atomic(output.with_suffix('.performance.json'), canonical(existing['performance']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=MODES)
    parser.add_argument('projection', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--annotations', type=Path)
    parser.add_argument('--cache', type=Path)
    args = parser.parse_args()
    capture(args.mode, args.projection, args.annotations, args.output, args.cache)


if __name__ == '__main__':
    main()

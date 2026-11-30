"""Run registered, trusted external algorithm adapters through the stage 3.4 oracle.

Only the development projection is accepted. Adapter stdin contains the label-free
workload and configuration. This is a process separation, not an OS sandbox:
untrusted code must be executed in an independently isolated environment.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'evaluation-stage-3.4'))
from artifacts import atomic
from capture import make_workload
from inputs import SCHEMA, canonical, digest, read, source_inputs
from experiment import experiment, compare

BASE = '9877499f3fd2255b31f3e043ab38628c67919dac'
ID = re.compile(r'[A-Za-z0-9_-]{1,120}')
RUNNERS = {'node': 'node', 'python': sys.executable}

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()

def checked_path(value):
    p = (ROOT / value).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():
        raise ValueError('adapter/asset must be inside checked-out repository')
    relative = str(p.relative_to(ROOT))
    if git('ls-files', '--', relative) != relative:
        raise ValueError('adapter/asset must be tracked')
    return p

def prepare(entry, workload, lock, head):
    if entry.get('mode', 'development') != 'development':
        raise ValueError('only development is allowed by this runner')
    if not ID.fullmatch(entry['id']) or entry['runner'] not in RUNNERS:
        raise ValueError('invalid registered adapter')
    if not isinstance(entry['configuration'], dict):
        raise ValueError('configuration must be a mapping')
    adapter = checked_path(entry['adapter'])
    assets = {}
    for value, expected in entry.get('assets', {}).items():
        p = checked_path(value)
        actual = digest(p.read_bytes())
        if actual != expected:
            raise ValueError('asset lock mismatch: ' + value)
        assets[value] = actual
    timeout = entry['timeout_seconds']
    if type(timeout) is not int or timeout <= 0:
        raise ValueError('explicit positive execution budget required')
    spec = {'entry': entry, 'head': head, 'base': BASE, 'adapter_sha256': digest(adapter.read_bytes()),
            'source_assets': assets, 'workload_sha256': digest(canonical(workload)),
            'projection_lock_sha256': digest(canonical(lock)), 'split': 'development',
            'execution_isolation': 'trusted process; not an OS sandbox'}
    return adapter, spec

def run_batch(entries, projection, annotations, registry):
    if git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('tracked worktree must be clean')
    head = git('rev-parse', 'HEAD')
    subprocess.run(['git', 'merge-base', '--is-ancestor', BASE, head], cwd=ROOT, check=True)
    queries, cases, _, freq = source_inputs('development', projection, annotations)
    workload = make_workload(queries, cases, freq)
    lock = read(HERE.parent / 'evaluation-stage-3.4' / 'input-lock.json')
    if not isinstance(entries, list) or len({e['id'] for e in entries}) != len(entries):
        raise ValueError('batch must have unique registered IDs')
    names = {}
    for entry in entries:
        adapter, spec = prepare(entry, workload, lock, head)
        identifier = entry['id'] + '-' + digest(canonical(spec))[:24]
        names[entry['id']] = identifier
        folder = registry / identifier
        atomic(folder / 'adapter-registration.json', canonical(spec))
        raw_path = folder / 'adapter-output.json'
        receipt_path = folder / 'adapter-receipt.json'
        if receipt_path.exists():
            receipt = read(receipt_path)
            if receipt['output_sha256'] != digest(raw_path.read_bytes()) or receipt['registration_sha256'] != digest(canonical(spec)):
                raise ValueError('adapter checkpoint corrupted')
        else:
            # Output data and resource measurements are separate. No reference labels
            # or annotation paths are passed in stdin, argv or environment.
            started = perf_counter()
            with tempfile.TemporaryDirectory() as work:
                inp = canonical({'workload': workload, 'configuration': entry['configuration'],
                                 'assets': {k: str(checked_path(k)) for k in spec['source_assets']}})
                env = {k: os.environ[k] for k in ('PATH', 'LANG', 'LC_ALL', 'SYSTEMROOT') if k in os.environ}
                proc = subprocess.run([RUNNERS[entry['runner']], str(adapter)], input=inp,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=work, env=env,
                                      timeout=entry['timeout_seconds'], check=True)
                value = json.loads(proc.stdout)
            value.update(schema=SCHEMA, mode='development', workload_sha256=spec['workload_sha256'],
                         algorithm={'id': entry['id'], 'version': head, 'configuration': entry['configuration'],
                                    'adapter_sha256': spec['adapter_sha256']}, source_sha=head)
            atomic(raw_path, canonical(value))
            atomic(receipt_path, canonical({'output_sha256': digest(raw_path.read_bytes()),
                                            'registration_sha256': digest(canonical(spec))}))
            # Not part of deterministic content. A failed/interrupted adapter leaves no final receipt.
            atomic(folder / 'adapter-performance.json', canonical({'wall_seconds': perf_counter()-started,
                                                                   'stderr_bytes': len(proc.stderr)}))
        e = {'id': identifier, 'mode': 'development', 'hypothesis': entry['hypothesis'],
             'projection': str(projection), 'predictions': str(raw_path), 'evaluation_sha': head,
             'change_from_prior': entry.get('change_from_prior')}
        if annotations is not None:
            e['annotations'] = str(annotations)
        if entry.get('compare_to'):
            previous = names.get(entry['compare_to'])
            if previous is None or previous == identifier:
                raise ValueError('compare_to must reference an earlier batch entry')
            e['compare_to'] = previous
        result = experiment(e, registry)
        print(canonical(result).decode(), end='')
    return names

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('projection', type=Path)
    parser.add_argument('registry', type=Path)
    parser.add_argument('--annotations', type=Path)
    args = parser.parse_args()
    run_batch(read(args.batch), args.projection.resolve(),
              args.annotations.resolve() if args.annotations else None, args.registry.resolve())

if __name__ == '__main__':
    main()

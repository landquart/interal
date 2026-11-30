"""Produce publication-safe working-set aggregates and replay receipts."""
import argparse
import gzip
from pathlib import Path

from artifacts import atomic
from experiment import compare, performance
from inputs import canonical, digest, read


def publish(mode, first, second, report_a, report_b, output):
    predictions = first.read_bytes()
    report = report_a.read_bytes()
    if predictions != second.read_bytes() or report != report_b.read_bytes():
        raise ValueError('independent replay differs')
    a = read(report_a)
    b = read(report_b)
    pred = read(first)
    comparison = compare(a, b)
    if not comparison['comparable'] or comparison['changes']:
        raise ValueError('unexpected replay change')
    published = {key: value for key, value in a.items() if key not in {'observations', 'errors', 'review_queue'}}
    published['performance'] = [performance(read(p.with_suffix('.performance.json'))) for p in (first, second)]
    published['replay'] = {'prediction_sha256': digest(predictions), 'report_sha256': digest(report),
                           'resource_files': len(pred['asset_shas']), 'comparison': 'no_row_changes',
                           'runs': 2, 'byte_identical': True}
    published['catalog_coverage']['20.01'] = {'status': 'captured_replay_only', 'value': published['replay']}
    published['catalog_coverage']['19.02'] = {'status': 'loader_local_only', 'value': published['performance']}
    published['catalog_coverage']['19.03'] = {'status': 'local_rss_bytes_only', 'value': [
        {k: measurement[k] for k in ('max_rss_kib', 'requests', 'bytes')} for measurement in published['performance']]}
    files = {f'{mode}.json': canonical(published),
             f'{mode}-details.jsonl.gz': gzip.compress(b''.join(canonical(row) for row in a['observations']), compresslevel=9, mtime=0),
             f'{mode}-errors.jsonl.gz': gzip.compress(b''.join(canonical(row) for row in a['errors']), compresslevel=9, mtime=0)}
    for name, data in files.items():
        atomic(output / name, data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['development', 'internal_validation'])
    for name in ('first', 'second', 'report_a', 'report_b', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    publish(**vars(args))

"""Generate read-only primary-source audit bound to exact held B85 scopes."""
import argparse, gzip, hashlib, json
from pathlib import Path
QUEUE = '3df0b08a2b54a336a5346ecdc62fb22741f5e264dcbd9922f9555d34403b92de'
RAW = 'bebfc79eb4231a0fc2b7c10e5347baecbe77ad5ab35426552a03b9ffc81dd925'
PARENT = 'e2294cba039d87bf0fd93f38d6cc3f9d9a792519'
def sha(blob):
    return hashlib.sha256(blob).hexdigest()
def build(queue, source):
    packed = queue.read_bytes()
    if sha(packed) != QUEUE:
        raise ValueError('Wrong compressed held queue')
    raw = gzip.decompress(packed)
    if sha(raw) != RAW:
        raise ValueError('Wrong decompressed held queue')
    held = [json.loads(row) for row in raw.splitlines()]
    if len(held) != 9:
        raise ValueError('Expected nine held scopes')
    out = {'base_commit': PARENT, 'base_queue_sha256': QUEUE,
           'source_sha256': sha(source.read_bytes()), 'scope_count': 0,
           'remaining': len(held), 'database_changes': 0, 'reports': []}
    for report in json.loads(source.read_text())['reports']:
        matches = [r for r in held if r['census_key'] == report['census_key']]
        if len(matches) != 1:
            raise ValueError('Missing or ambiguous source scope')
        r, = matches
        if (r['reference'], r['family'], r['source'][-1], r['slot']['glosses']) != (
                report['reference'], report['family'], report['sense'], report['glosses']):
            raise ValueError('Exact sense identity mismatch')
        if r['slot']['status'] != 'undecided':
            raise ValueError('Unexpected recorded scope disposition')
        out['reports'].append(dict(report, source_locator=r['source'],
                                   remains_open=True, ranking_changed=False,
                                   frequency_changed=False, admission=False))
    out['scope_count'] = len(out['reports'])
    return out
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--queue', type=Path, required=True)
    p.add_argument('--evidence', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(build(a.queue, a.evidence), sort_keys=True, ensure_ascii=False))

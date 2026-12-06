#!/usr/bin/env python3
"""Apply a reviewed exact-ID extension after the locked frequency replay."""
import argparse
import gzip
import json
import tempfile
from pathlib import Path

from apply_stage643_verified_increment import payload_sha, run, rows
from restore_stage643_locked_projection import canon, require, ro, sha

BASELINE = 'ed693d6b573c4cf498de6a72e0c62ed35ad3bc62c7b38e73a9b8a820e8b247ca'
PACK = Path(__file__).with_name('closeout-replay-20261206')
BATCHES = [('29f67031f232feb06e4eef7180b2360c31ae89da692d59d12ab390cfc0193b9e',
            'es-reglaje-regional-exact-201.jsonl.gz')]


def apply(index, owner, queue, out):
    require(sha(index) == BASELINE, 'post-frequency baseline digest mismatch')
    batch = []
    with ro(index) as frozen, ro(owner) as authority:
        for digest, name in BATCHES:
            path = PACK / name
            require(sha(path) == digest, 'unreviewed late proof packet')
            for item in rows(path):
                data = frozen.execute('select payload from intake_identity where id=?', (item['scope'],)).fetchone()
                require(data is not None, 'late arbitrary scope not in frozen intake')
                exact = json.loads(data[0])
                require(payload_sha(exact) == item['exact_identity_payload_sha256'], 'late intake digest mismatch')
                require(not any(authority.execute(sql, params).fetchone() for sql, params in (
                    ('select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status=? and e.language=? and e.word=?',
                     ('excluded', item['language'], item['word'])),
                    ('select 1 from batch_owner_review where scope_id=?', (item['scope'],)),
                    ('select 1 from catalog_owner_decision_history where id=?', (item['scope'],)))),
                    'owner boundary for late ordinary scope')
                require(item['proof']['exact_authorized_scope_locus'] in exact['source_loci'],
                        'frozen sense locus mismatch')
            batch.append((digest, path))
    require(not out.exists(), 'cannot overwrite existing output')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / 'result'
        input_path = Path(tmp) / 'input.json'
        input_path.write_text(json.dumps({'sha256': BASELINE}))
        run(index, input_path, owner, queue, batch, staged)
        receipt = json.loads((staged / 'receipt.json').read_text())
        applied = set(receipt['new_scope_ids'])
        old = rows(queue)
        new = [r for r in old if r['id'] not in applied]
        require(len(old) - len(new) == len(applied), 'unexpected queue identity drift')
        (staged / 'remaining.jsonl.gz').write_bytes(gzip.compress((''.join(canon(row)+chr(10) for row in new)).encode(), mtime=0))
        staged.rename(out)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('index', 'owner', 'queue', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    apply(**vars(parser.parse_args()))

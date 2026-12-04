"""Apply already-published 6.4.2 decisions using the original SQLite writers."""

import argparse
from contextlib import closing, contextmanager
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch


PINS = {
    'cross-edition': '96c5cbc0f5184a887dec48e047de14a5a480e2773c224c7f23a139b04be21fce',
    'remaining': '89d24bf405df2959e0c705c40ff24c381c85445384c4811b8174252b35fc920f',
    'finite-gap': '8ec6c86da2c23134da1ef95c6d304226fcdc1ef2b2c15a1d4eb6eaef9738fbc2',
    'gate-v2': 'fd484a57d3d048d5002555327bd6de4debdd056dba25af648d01c860fff9a7b6',
}


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def apply_delta(module, name, models, base, out, handoff, logical_replay):
    packet = models / f'stage642-{name}-delta.json'
    if sha(packet) != PINS[name]:
        raise ValueError(f'Published delta differs: {packet}')
    delta = json.loads(packet.read_bytes())
    m, d, e = (delta[key] for key in ('memberships', 'decisions', 'evidence'))
    if name == 'gate-v2':
        with patch.object(module, 'build', return_value=(None, m, e, d)), \
             patch.object(module, 'crosswalk', return_value=delta['prior_gate_crosswalk']):
            module.apply(base, out, {}, handoff)
    elif name == 'remaining':
        with patch.object(module, 'plan', return_value=(m, d, e, delta['reviews'], None)), \
             patch.object(module, 'census', return_value=delta['prior_gate_crosswalk']):
            module.apply(base, out, None, None, handoff)
    else:
        with patch.object(module, 'plan', return_value=(m, d, e, delta['reviews'])):
            if name == 'cross-edition':
                module.apply(base, out, None, None)
            else:
                module.apply(base, out, None, None, handoff)
    expected = delta['receipt']['output_sha256']
    actual = sha(out)
    if actual != expected and not logical_replay:
        raise ValueError(f'{name} output differs: {actual} (expected {expected})')
    print(name, actual, 'byte-identical' if actual == expected else f'expected {expected}', flush=True)


@contextmanager
def closing_transaction(*args, **kwargs):
    with closing(_CONNECT(*args, **kwargs)) as connection, connection:
        yield connection


_CONNECT = sqlite3.connect


def read_export(path, key):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        records = [json.loads(line) for line in stream]
    ids = {key(row) for row in records}
    if len(records) != len(ids):
        raise ValueError(f'Duplicate export identity in {path}')
    return {key(row): row for row in records}


def verify_checkpoint(base, final, checkpoint, handoff):
    keys = {'stage642-model-frequency-handoff.jsonl.gz': 'id',
            'stage642-final-development-queue.jsonl.gz': 'archived_scope',
            'stage642-source-links-handoff.jsonl.gz': 'source_reading_ref'}
    for name, key_field in keys.items():
        expected = read_export(checkpoint / 'handoff' / name, lambda row: row[key_field])
        observed = read_export(handoff / name, lambda row: row[key_field])
        if observed != expected:
            raise ValueError(f'Checkpoint row contents differ: {name}')
        print(name, len(observed), 'identical records', flush=True)
    with _CONNECT(base.as_uri() + '?mode=ro', uri=True) as original, _CONNECT(final.as_uri() + '?mode=ro', uri=True) as rebuilt:
        for table in ('effective_decision', 'owner_decision'):
            before = list(original.execute(f'SELECT * FROM {table} ORDER BY 1'))
            after = list(rebuilt.execute(f'SELECT * FROM {table} ORDER BY 1'))
            if before != after:
                raise ValueError(f'Prior authority changed: {table}')
        crosswalk = json.loads((checkpoint / 'handoff' / 'stage642-gate-v2-delta.json').read_bytes())['prior_gate_crosswalk']
        expected = {(r['query'], r['language'], r['word']): r for r in crosswalk}
        after = {(q, l, w): json.loads(p) for q, l, w, p in rebuilt.execute(
            'SELECT query, language, word, payload FROM stage642_prior_gate_crosswalk_v2')}
        if after != expected or len(after) != 423:
            raise ValueError('Gate v2 crosswalk rows differ')
        if rebuilt.execute('SELECT COUNT(*) FROM stage642_current_intake_disposition_v2').fetchone() != (1322,):
            raise ValueError('Current intake count differs')


def apply_initial(models, original, out, logical_replay):
    import apply_stage642_memberships as memberships
    import apply_stage642_queue_delta as queue_delta
    import apply_stage642_identity_recovery as identity
    import apply_stage642_intake_recovery as recovery
    import apply_stage642_intake_followup as followup

    if sha(original) != 'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1':
        raise ValueError('Owner base source-lock differs')
    base = original
    for module, name, count in [(memberships, 'memberships', 421), (queue_delta, 'queue', 664),
                                (identity, 'identity', 688), (recovery, 'intake', 875),
                                (followup, 'intake-followup', 1831)]:
        target = out / f'{name}.sqlite'
        if module is identity:
            module.apply(base, target, models, models / 'stage642-identity-recovery.json.gz')
        elif logical_replay and module in (recovery, followup):
            loaded = module.load(models)
            with patch.object(module, 'load', return_value=({**loaded[0], 'base_sha256': sha(base)}, *loaded[1:])):
                module.apply(base, target, models)
        else:
            module.apply(base, target, models)
        with _CONNECT(target.as_uri() + '?mode=ro', uri=True) as db:
            actual = db.execute('SELECT COUNT(*) FROM stage642_model_frequency_handoff').fetchone()[0]
        if actual != count:
            raise ValueError(f'Unexpected active membership count {actual} at {name}')
        print(name, actual, sha(target), flush=True)
        base = target
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--base', type=Path, required=True, help='Pinned owner-base.sqlite')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--logical-replay', action='store_true', help='Verify exact exported rows on a different SQLite build')
    args = parser.parse_args()
    models, base, out = args.models.resolve(), args.base.resolve(), args.out.resolve()
    sys.path.insert(0, str(models))
    import reconcile_stage642_cross_edition as cross_edition
    import reconcile_stage642_remaining as remaining
    import reconcile_stage642_finite_gaps as finite_gaps
    import reconcile_stage642_gate_v2 as gate_v2

    out.mkdir(parents=True, exist_ok=True)
    original = base
    with patch.object(sqlite3, 'connect', side_effect=closing_transaction):
        base = apply_initial(models, base, out, args.logical_replay)
        for name, module in [('cross-edition', cross_edition), ('remaining', remaining),
                             ('finite-gap', finite_gaps), ('gate-v2', gate_v2)]:
            target = out / f'{name}.sqlite'
            if args.logical_replay:
                with patch.object(module, 'BASE', sha(base)):
                    apply_delta(module, name, models, base, target, out / f'{name}-handoff', True)
            else:
                apply_delta(module, name, models, base, target, out / f'{name}-handoff', False)
            base = target
    verify_checkpoint(original, base, args.checkpoint, out / 'gate-v2-handoff')


if __name__ == '__main__':
    main()

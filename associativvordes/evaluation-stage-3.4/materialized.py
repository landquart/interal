"""Exact scope audit of published v5 routes independently reviewed in stage 2.2."""
from collections import Counter
import gzip

from inputs import HERE, digest, read, rows
import reference as ref

POS = {'supported_scoped', 'confirmed_missing_materialized_link'}
NEG = {'false_membership', 'false_for_specified_reading', 'false_join', 'false_component', 'excluded_for_correspondence'}


def audit():
    root = HERE.parents[1]
    directory = root / 'audit/associative-index-stage-2.2'
    for name, sha in read(HERE/'input-lock.json')['audit_controls'].items():
        if digest((directory / name).read_bytes()) != sha:
            raise ValueError(f'development control differs: {name}')
    locators = read(directory/'family-locators.json')
    result = []
    shards = {}
    for row in rows(directory/'reviewed-cases.jsonl'):
        locator = locators[row['case']]
        path = locator.get('member_shard')
        if not path or not row.get('family_id') or locator['family_id'] != row['family_id']:
            continue
        if path not in shards:
            with gzip.open(root/path, 'rt', encoding='utf-8') as stream:
                import json
                shards[path] = json.load(stream)
        relevant = shards[path].get(row['family_id'], [])
        # This is a raw relation exposure for the locator's spelling.
        # The v5 layer cannot evaluate the specific sense.
        hits = [item['lemma_id'] for item in relevant if item['word'] == row['word']]
        kind = row['decision_kind']
        label = 'confirmed' if kind in POS else 'rejected' if kind in NEG else 'unassessed'
        result.append({**row, 'id': row['case'], 'label': label, 'v5_lemma_ids': sorted(hits),
                       'prediction': 'confirmed' if hits else 'not_emitted'})
    return {'scope': 'stage22_controls_for_materialized_spelling_routes_only',
            'known_inclusion': ref.membership(result), 'observations': result,
            'by_language': {lang: dict(Counter(r['decision_kind'] for r in result if r['language'] == lang))
                            for lang in sorted({r['language'] for r in result})}}

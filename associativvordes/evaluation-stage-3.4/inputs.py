"""Pinned, label-free workloads and independently scoped evaluation inputs."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGUAGES = ('de', 'en', 'es', 'fr', 'it', 'ru')
MODES = ('development', 'internal_validation')
SCHEMA = 'interal-evaluation-3.4-v1'


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':')) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding='utf-8') as file:
        return [json.loads(line) for line in file if line.strip()]


def unique(items, key='id'):
    result = {}
    for row in items:
        identity = row[key]
        if not isinstance(identity, str) or not identity or identity in result:
            raise ValueError(f'invalid or duplicate {key}: {identity}')
        result[identity] = row
    return result


def verified_read(directory, names, pin):
    ledger = directory / 'SHA256SUMS.json'
    if digest(ledger.read_bytes()) != pin:
        raise ValueError('source ledger differs from pinned SHA256')
    hashes = read(ledger)
    data = {}
    for name in names:
        path = directory / name
        if digest(path.read_bytes()) != hashes[name]:
            raise ValueError(f'source file verification failed: {name}')
        data[name] = rows(path) if path.suffix == '.jsonl' else read(path)
    return data


def source_inputs(mode, projection, annotations=None):
    if mode not in MODES:
        raise ValueError('closed evaluation requires a separate custodian process')
    if projection.name != mode or (mode != 'development' and annotations is not None):
        raise ValueError('projection or annotations are outside the requested mode')
    lock = read(HERE / 'input-lock.json')
    for name, sha in lock['evaluator_protocol_files'].items():
        if digest((HERE.parent / 'evaluation-stage-3.3' / name).read_bytes()) != sha:
            raise ValueError(f'evaluation specification differs: {name}')
    tables = verified_read(projection, ['projection.json', 'families.jsonl', 'elements.jsonl',
        'effective_memberships.jsonl', 'lexemes.jsonl', 'senses.jsonl'], lock['projections'][mode])
    if tables['projection.json']['split'] != mode:
        raise ValueError('invalid projection split')
    families = unique(tables['families.jsonl'])
    elements = unique(tables['elements.jsonl'])
    lexemes = unique(tables['lexemes.jsonl'])
    senses = unique(tables['senses.jsonl'])
    queries = {}
    cases = []

    def add(row):
        fid, language = row['family_id'], row['language']
        if fid not in families or language not in LANGUAGES:
            raise ValueError('cross-split annotation or unsupported language')
        family = families[fid]
        element = elements[family['element_id']]
        query_id = f'{fid}/{language}'
        row['query_id'] = query_id
        row['element_kind'] = element.get('kind')
        queries[query_id] = {'id': query_id, 'family_id': fid, 'language': language,
                             'element': element['form'], 'target_meaning': family['meaning'],
                             'element_kind': element.get('kind')}
        cases.append(row)

    for row in unique(tables['effective_memberships.jsonl']).values():
        lexeme, sense = lexemes[row['lexeme_id']], senses[row['sense_id']]
        if sense['lexeme_id'] != lexeme['id']:
            raise ValueError('invalid lexeme/sense reference')
        if row['family_id'] not in families:
            continue  # scoped archive records remain in the original projection
        add({'id': row['id'], 'family_id': row['family_id'], 'language': lexeme['language'],
             'lemma': lexeme['lemma_candidate'], 'lexeme_id': lexeme['id'], 'sense_id': sense['id'],
             'label': 'confirmed' if row.get('scientific_label') == 'confirmed' else 'not_reviewed',
             'tier': 'etalon_overlay' if row.get('scientific_label') == 'confirmed' else 'working_etalon',
             'evidence': row.get('independent_evidence', []), 'classes': []})
    relations = []
    if annotations is not None:
        files = ['reviewed.jsonl', 'probability-source-decisions.jsonl', 'probability-review-status.jsonl',
                 'relations.jsonl', 'reviewed-frequency-observations.jsonl', 'probability-frequency-observations.jsonl',
                 'reviewed-conditional-F.jsonl', 'probability-conditional-F.jsonl']
        docs = verified_read(annotations, files, lock['annotations'])
        for filename, tier in [('reviewed.jsonl', 'targeted_review'),
                               ('probability-source-decisions.jsonl', 'probability_reviewed')]:
            for row in unique(docs[filename]).values():
                if row.get('split') != 'development' or row.get('gold_release') is not False:
                    raise ValueError('unexpected scope of source review')
                add({**row, 'tier': tier, 'label': row['membership_status'], 'classes': row.get('classes', row.get('error_classes', []))})
        for row in unique(docs['probability-review-status.jsonl'], 'candidate_id').values():
            if row['review_status'] == 'not_reviewed':
                if row['split'] != 'development' or row['independent_test'] is not False:
                    raise ValueError('unexpected scope of probability queue')
                add({'id': row['candidate_id'], 'family_id': row['family_id'], 'language': row['language'],
                     'lemma': row['normalized_spelling'], 'label': 'not_reviewed', 'tier': 'probability_reviewed',
                     'sense_id': None, 'lexeme_id': None, 'evidence': [], 'classes': []})
        relations = docs['relations.jsonl']
        frequency = docs['reviewed-frequency-observations.jsonl'] + docs['probability-frequency-observations.jsonl']
    else:
        frequency = []
    case_by_id = unique(cases)
    if annotations is not None:
        conditional = docs['reviewed-conditional-F.jsonl'] + docs['probability-conditional-F.jsonl']
        for row in unique(conditional, 'case_id').values():
            case_by_id[row['case_id']]['literal_F_reference'] = [row.get('F_min'), row.get('F_max')]
    for rel in unique(relations).values():
        if any(case not in case_by_id for case in rel['case_ids']):
            raise ValueError('unresolved relation reference')
    return queries, case_by_id, relations, frequency


def resolve_prediction_key(row, aliases):
    """Crosswalk is evaluator-owned. Never infer identity from spelling."""
    def field(name):
        value = row.get(name)
        return aliases.get(name, {}).get(value, value)
    return tuple(field(name) for name in ('family_id', 'language', 'lexeme_id', 'sense_id'))

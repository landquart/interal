"""Replay documented native formations on exact parent memberships from stage 6.4.2."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import base64
import gzip
import json
import re
import sqlite3

from load_stage643_reviewed_model_batches import EXCLUSIONS
from select_stage643_observed_representatives import ALLOWED, read as read_locked_jsonl

PINS = {
    'stage642-intake-additional-evidence.jsonl.gz': '34e677053ca115383111e27ea874149a482a6dbeac2f545be64352477c06a11e',
    'stage642-intake-additional-memberships.jsonl.gz': '0618f07bd82aa28fee5d42606443580119ef8ff007b38781d38c4ea1a1b293ad',
    'stage642-intake-followup-evidence.jsonl.gz': '06c441af8028441bd7b33b0d3af34d4bc947632ded5971ef69116f56f7f09f0b',
    'stage642-intake-followup-memberships.jsonl.gz': '5579297c5e319a237c3ebfd13753c41c18c0397816bb3894c708b16fdc197320',
}
LEGACY_EVIDENCE_SOURCE = 'stage642-archive-legacy-evidence.jsonl.gz'
LEGACY_EVIDENCE_PIN = '7cd12c51e25953bfe64e16e457d020996ba514d3fbdbccc5697e75e0fa1f47c0'
LEGACY_HANDOFF_SOURCE = 'stage642-full.jsonl.gz'
LEGACY_HANDOFF_PIN = '4ed42b5eafa747f7a768cf44cd33d34f507bb4e611102ba4b0b2d53f527682b2'
BASE_SHA256 = 'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
GERMAN_BASE_SOURCE = 'stage642-intake-de-original-articles.jsonl.gz'
GERMAN_BASE_PIN = 'c4ef05bed0a779833a74cd67004f3cc5b7e38ee1dca186f2a3592cd102a1cc82'
DIRECT_REVIEW = {
    'retained_national_base_explicit_native_formation',
    'editorially reviewed native derivation/compound, exact retained national correspondence and reading-specific attestation',
}
IDENTITY = ('id', 'lexeme_id', 'lexical_head_id', 'sense_id', 'family', 'language', 'pos', 'word', 'decision_id')
LATER_FORMATION = re.compile(r'präfix|präfig|vorsilbe|префикс|пристав|rückbild|rückform|rückableit|обратн', re.I)
PENDING = 'formation_pending_outside_replayed_national_archival_queue'


def jsonl(raw):
    return [json.loads(line) for line in raw.splitlines()]


def read_pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f'Source hash differs for {path.name}')
    return jsonl(gzip.decompress(raw))


def encode(path, rows):
    raw = b''.join((json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()
                   for row in rows)
    packed = gzip.compress(raw, mtime=0)
    path.write_bytes(base64.encodebytes(packed))
    return {'count': len(rows), 'sha256': sha256(packed).hexdigest(), 'uncompressed_sha256': sha256(raw).hexdigest()}


def same_reading(row, saved, document):
    return (all(row[k] == saved[k] for k in IDENTITY)
            and document['id'] in row['evidence_ids']
            and document['id'] in saved['evidence_ids']
            and document['record'].get('source_locus') in row['source_loci']
            and saved['gloss'] in document['record'].get('glosses', [])
            and all(row[k] == document[k] for k in ('family', 'language', 'word')))


def textus_base_bridge(original, proof, german_text):
    if original['family_id'] != 'et11:family:tex':
        return None
    if (original['id'], original['word'], original['language']) == ('et11:membership:11999', 'Text', 'de'):
        if original['gloss'] not in german_text['article']['senses'][0]['glosses']:
            raise ValueError('German Text base reading differs')
        return {'model': 'stage643:model:tex:de:latin-pivot:textus',
                'earlier_formation': ['texere', 'textus', 'Text'],
                'source_locus': ['de', german_text['archive_sha256'], german_text['line'], german_text['raw_sha256'], 0],
                'etymology': german_text['article']['etymology_texts']}
    if (original['id'], original['word'], original['language']) == ('et11:membership:12038', 'текст', 'ru'):
        etymology = proof['etymology_texts']
        if any('От сущ. текст, далее из лат. textus' in line and 'texere' in line for line in etymology):
            return {'model': 'stage643:model:tex:ru:latin-pivot:textus',
                    'earlier_formation': ['texere', 'textus', 'текст'],
                    'source_locus': proof['source_locus'], 'etymology': etymology}
    return None


def formation(row, saved, document, parent_models, components, models_by_key, german_text):
    if not same_reading(row, saved, document):
        return None, 'source_identity_unaligned'

    proof = document['record']
    route = proof['candidate_route']
    parent = proof.get('prior_confirmed_specific_correspondence') or proof.get('previous_correspondence')
    if not parent or proof.get('review_rule') not in DIRECT_REVIEW:
        return None, 'direct_parent_unproven'

    clause = route.get('construction', '')
    etymology = proof.get('etymology_texts', [])
    if (route.get('method') not in {'native_compound', 'native_derivation'}
            or not clause or not any(clause in line for line in etymology)
            or any(LATER_FORMATION.search(line) for line in etymology)):
        return None, 'formation_order_or_direction_requires_review'

    original = json.loads(parent['payload'])
    parent_id = parent['id']
    if (route.get('anchor') != [row['language'], original['word']]
            or route.get('language') != row['language'] or route.get('word') != row['word']
            or route.get('pos') != row['pos']
            or original['id'] != parent_id or original['lexeme_id'] != parent['lexeme_id']
            or original['sense_id'] != parent['sense_id']
            or original['family_id'] != row['family'] or original['language'] != row['language']
            or original['split'] != 'development' or original['source_status'] != 'confirmed'):
        return None, 'parent_identity_unaligned'
    bridge = None
    if original['role'] == 'base':
        bridge = textus_base_bridge(original, proof, german_text)
        if not bridge or bridge['model'] not in models_by_key:
            return None, 'national_base_requires_first_formative_analysis'
        models = [models_by_key[bridge['model']]]
    elif original['effective_state'] == 'derivative_working_only':
        models = parent_models.get(parent_id, [])
    else:
        return None, 'parent_identity_unaligned'
    if len(models) != 1:
        return None, 'parent_first_formation_requires_review'
    model, = models
    labels = components.get(model['model'], set())
    if (len(labels) != 1 or model['family'] != row['family'] or model['language'] != row['language']):
        return None, 'parent_formative_not_unique'
    component, = labels

    return {
        **{k: row[k] for k in IDENTITY},
        'source_locus': proof['source_locus'], 'evidence_id':document['id'],
        'source_reading': saved['gloss'], 'source_formation': etymology,
        'method': route['method'], 'parent_membership_id': parent_id,
        'parent_lexeme_id': original['lexeme_id'], 'parent_sense_id':original['sense_id'],
        'parent_word': original['word'], 'parent_archive_source': original['locator'],
        'parent_archive_evidence_ids': original['evidence_ids'],
        'parent_formation_bridge': bridge,
        'documented_model': model['model'], 'documented_first_component': component,
        'for_streams': [5, 6], 'frequency_F': None, 'production': False,
    }, None



def legacy_parent_route(row, saved, document, archive):
    if (document['kind'] != 'native' or document['original_status'] not in {
            'confirmed_documentary', 'confirmed_documentary_current_correspondence'}
            or document.get('locus') not in row['source_loci']):
        return None
    record = document['record']
    query = row['family'].replace(':family:', ':element:')
    if record.get('query', record.get('source_query')) != query:
        return None
    reading = record.get('source_reading', {})
    glosses = reading.get('glosses', [saved['gloss']])
    if saved['gloss'] not in glosses:
        return None
    if ('archive_anchor' not in record or row['pos'] != 'noun' or not record.get('explicit_component')
            or reading.get('template_slot') is None or not record.get('documentary_alignment')):
        return None
    anchor = record['archive_anchor']
    archived_identity = {'lexeme_id':anchor['lexeme'],'sense_id':anchor['sense'],'gloss':anchor['archive_gloss']}
    parent_id = 'et11:membership:' + anchor['archive_id']
    base = record['explicit_component']
    construction = f'Documented component {base!r}, template slot {reading["template_slot"]}'
    found = archive.execute('select payload from archival_diagnostic where id=? and split=?',
                            (parent_id,'development')).fetchone()
    if not found or document['locus'][1:4] != [reading.get('archive_sha256'),reading.get('line'),reading.get('raw_sha256')]:
        return None
    parent = json.loads(found[0])
    if parent['word'] != base or any(parent[k] != value for k,value in archived_identity.items()):
        return None
    return {**document,'record':{
        'review_rule':'retained_national_base_explicit_native_formation',
        'candidate_route':{'method':'native_compound','construction':construction,'anchor':[row['language'],base],
                           'language':row['language'],'word':row['word'],'pos':row['pos']},
        'prior_confirmed_specific_correspondence':{**parent,'payload':found[0]},
        'source_locus':document['locus'],'glosses':glosses,'etymology_texts':[construction],
    }}

def source_components(work, registry, known):
    components = defaultdict(set)
    for model in registry:
        for key in ('working_representative', 'conditional_representative'):
            member = model.get(key)
            if member and member.get('first_component'):
                components[model['model']].add(member['first_component'])

    for path in sorted(work.glob('stage643-*')):
        if path.name.endswith('-models.json.gz.b64.txt'):
            raw = gzip.decompress(base64.b64decode(path.read_bytes()))
        elif path.suffix == '.json' and ('models' in path.name or 'formation' in path.name):
            raw = path.read_bytes()
        else:
            continue
        data = json.loads(raw)
        for record in data.get('records', []) if isinstance(data, dict) else ():
            if not isinstance(record, dict):
                continue
            uid = record.get('scope')
            key = record.get('documented_model')
            if key and (uid, key) in known and record.get('documented_first_component'):
                components[key].add(record['documented_first_component'])
    return components


def reconcile(input_dir, replay_dir, output_dir, archive_path, replay_receipt=None, pending_ids=None):
    with archive_path.open('rb') as archive_file:
        from hashlib import file_digest
        if file_digest(archive_file, 'sha256').hexdigest() != BASE_SHA256:
            raise ValueError('Original SQLite archive hash differs')
    with sqlite3.connect(archive_path.resolve().as_uri()+'?mode=ro', uri=True) as archive:
        return reconcile_with_archive(input_dir, replay_dir, output_dir, archive, replay_receipt, pending_ids)


def reconcile_with_archive(input_dir, replay_dir, output_dir, archive, replay_receipt=None, pending_ids=None):
    work = Path(__file__).parent
    receipt = json.loads((work/'stage643-national-round18-integrated-receipt.json').read_bytes())
    intake_name = 'stage642-incremental-intake'
    intake_bytes = base64.b64decode((work/f'stage643-national-round18-{intake_name}.jsonl.gz.b64.txt').read_bytes())
    if sha256(intake_bytes).hexdigest() != receipt['outputs'][intake_name]['sha256']:
        raise ValueError('Stage 6.4.2 intake identity hash differs')
    intake = [q for q in jsonl(gzip.decompress(intake_bytes)) if q['review_lane'] == PENDING]
    if pending_ids is not None:
        intake = [q for q in intake if q['id'] in pending_ids]
        if {q['id'] for q in intake} != pending_ids:
            raise ValueError('Requested identities are missing from the locked Stage 6.4.2 intake')
    expected_replay = (json.loads(replay_receipt.read_bytes())
                       if replay_receipt is not None else receipt['replay_after'])
    registry_bytes = gzip.decompress((replay_dir/'working-model-registry.jsonl.gz').read_bytes())
    if sha256(registry_bytes).hexdigest() != expected_replay['working-model-registry_sha256']:
        raise ValueError('Replayed national registry hash differs')
    registry = jsonl(registry_bytes)
    parent_models = defaultdict(list)
    for model in registry:
        exact = set(model.get('new_documented_scopes', []))
        for key in ('working_representative', 'conditional_representative'):
            if model.get(key):
                exact.add(model[key]['scope'])
        for uid in exact:
            parent_models[uid].append(model)
    old_registry_receipt = json.loads((work/'stage643-working-representatives-registry-20261203.json').read_bytes())
    original_pin = old_registry_receipt['source_digests']['reviewed']
    original_bindings = read_locked_jsonl(work, 'integrated-reviewed-bindings', original_pin)
    models_by_key = {model['model']: model for model in registry}
    current_keys = defaultdict(set)
    for model in registry:
        for uid in model.get('archived_scopes_retained', ()):
            current_keys[uid].add(model['model'])
    blocker_path = replay_dir/'archived-group-blockers.jsonl.gz'
    blocker_bytes = gzip.decompress(blocker_path.read_bytes())
    if sha256(blocker_bytes).hexdigest() != expected_replay['archived-group-blockers_sha256']:
        raise ValueError('Replayed national archive blocker hash differs')
    open_scopes = {uid for group in jsonl(blocker_bytes)
                   for uid in group['scopes_awaiting_current_formative_proof']}
    exclusions = {(row['language'], row['word'].casefold()) for name in EXCLUSIONS
                  for row in jsonl(gzip.decompress((work/name).read_bytes()))}
    prior_components = defaultdict(set)
    for row in original_bindings:
        key = row.get('documented_model')
        model = models_by_key.get(key)
        uid = row['scope']
        if (model and uid not in open_scopes
                and not (current_keys[uid] - {key})
                and (row['language'], row['word'].casefold()) not in exclusions
                and row['authority'] in ALLOWED and row['role'] != 'base'
                and not row.get('owner_derivative_rank_exclusion') and row.get('documented_first_component')):
            if model not in parent_models[uid]:
                parent_models[uid].append(model)
            prior_components[key].add(row['documented_first_component'])
    known = {(uid, m['model']) for uid, models in parent_models.items() for m in models}
    components = source_components(work, registry, known)
    for key, labels in prior_components.items():
        components[key].update(labels)
    german_article_rows = read_pinned(input_dir/GERMAN_BASE_SOURCE, GERMAN_BASE_PIN)
    german_text, = [a for a in german_article_rows
                    if a['edition'] == 'de' and a['line'] == 2198
                    and a['article']['word'] == 'Text'
                    and 'lateinisch textus' in a['article']['etymology_texts'][0]]
    editorial = {}
    saved_rows = {}
    for name, pin in sorted(PINS.items()):
        destination = editorial if '-evidence.' in name else saved_rows
        for row in read_pinned(input_dir/name, pin):
            if row['id'] in destination and destination[row['id']] != row:
                raise ValueError(f'Conflicting source records for {row["id"]}')
            destination[row['id']] = row

    legacy = {row['id']:row for row in read_pinned(input_dir/LEGACY_EVIDENCE_SOURCE, LEGACY_EVIDENCE_PIN)}
    legacy_saved = {row['id']:row for row in read_pinned(input_dir/LEGACY_HANDOFF_SOURCE, LEGACY_HANDOFF_PIN)}
    resolved, remaining = [], []
    for row in intake:
        docs = [editorial[i] for i in row['evidence_ids'] if i in editorial]
        saved = saved_rows.get(row['id'])
        if saved and len(docs) == 1:
            assignment, reason = formation(row, saved, docs[0], parent_models, components, models_by_key, german_text)
        else:
            assignment, reason = None, 'exact_saved_formation_proof_unavailable'
        if not assignment:
            legacy_docs = [legacy[i] for i in row['evidence_ids'] if i in legacy]
            saved_legacy = legacy_saved.get(row['id'])
            if saved_legacy and len(legacy_docs) == 1:
                adapted = legacy_parent_route(row, saved_legacy, legacy_docs[0], archive)
                if adapted:
                    assignment, reason = formation(
                        row, saved_legacy, adapted, parent_models, components, models_by_key, german_text)
                    if assignment:
                        assignment['evidence_reference'] = legacy_docs[0]['ref']
                        assignment['component_template_slot'] = legacy_docs[0]['record']['source_reading']['template_slot']
        if assignment:
            resolved.append(assignment)
        else:
            remaining.append({**row, 'model_review_status': reason})

    groups = {r['model']:r for r in registry}
    by_model = defaultdict(lambda: defaultdict(list))
    for row in resolved:
        by_model[row['documented_model']][row['lexeme_id']].append(row)
    holds = [
        {'documented_model':key,'existing_working_representative':groups[key].get('working_representative'),
         'candidates': [
             {'lexeme_id':lexeme,'word':rows[0]['word'],'membership_ids':sorted(r['id'] for r in rows),
              'sense_ids': sorted({r['sense_id'] for r in rows})}
             for lexeme, rows in sorted(lexemes.items())
         ], 'representative_status':'exact_frequency_comparison_required',
         'for_streams':[5,6]}
        for key, lexemes in sorted(by_model.items())
    ]
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = 'stage643-stage642-incremental-formation'
    outputs = {}
    for name, data in [('models',resolved), ('remaining',remaining), ('competitor-handoff',holds)]:
        outputs[name] = encode(output_dir/f'{prefix}-{name}.jsonl.gz.b64.txt',data)
    result = {
        'schema':'stage643-stage642-incremental-formation/1',
        'archive_replay_sha256':expected_replay['working-model-registry_sha256'],
        'intake_count':len(intake), 'model_bindings':len(resolved),
        'resolved_by_language':dict(Counter(q['language'] for q in resolved)),
        'remaining_by_language':dict(Counter(q['language'] for q in remaining)),
        'remaining_by_reason':dict(Counter(q['model_review_status'] for q in remaining)),
        'prior_models_with_new_competitors':len(by_model),
        'distinct_model_lexeme_pairs':sum(len(lexemes) for lexemes in by_model.values()),
        'models_with_an_existing_working_representative':sum(bool(q['existing_working_representative']) for q in holds),
        'source_inputs':{**PINS, GERMAN_BASE_SOURCE: GERMAN_BASE_PIN,
                         LEGACY_EVIDENCE_SOURCE: LEGACY_EVIDENCE_PIN, LEGACY_HANDOFF_SOURCE: LEGACY_HANDOFF_PIN},
        'archival_sqlite_sha256':BASE_SHA256,'prior_exact_bindings_sha256':original_pin,'outputs':outputs,
        'membership_changed':False,'frequency_changed':False,'production_changed':False,
        'global_representative_certified':False,
    }
    (output_dir/f'{prefix}-receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source_packets',type=Path)
    parser.add_argument('national_replay',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('archive',type=Path)
    parser.add_argument('--replay-receipt', type=Path)
    parser.add_argument('--pending-ids', type=Path, help='JSON array of exact membership IDs')
    args = parser.parse_args()
    pending_ids = set(json.loads(args.pending_ids.read_bytes())) if args.pending_ids else None
    print(json.dumps(reconcile(args.source_packets,args.national_replay,args.output,args.archive,
                               args.replay_receipt,pending_ids), sort_keys=True))

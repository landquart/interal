"""Apply individually reviewed development readings to a frozen Gate v2 copy."""

import argparse
from contextlib import closing
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

from apply_stage642_memberships import canonical, digest, sha
from export_stage642_handoff import export


BASE_PINS = {
    '014c7da91e162142ffacd5193363ad4853cdbaf44a5162936ca632289be3aa97',
    'ed8ec6881aaf6f24fce0c6be4e81a7a78fe43af8858568194e6b0b7f66dfef79',
}
RAW_PINS = {
    'de': '3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',
    'ru': '98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',
    'es': '206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1',
}
OWNER_PIN = '8a3879362ee1e2fb4f5e9dc9ea2a726630a0bbfad1bc291d6d6e6a53f07501cb'
OWNER_BANS = 'membership-manual-decisions-20261203.json'
OWNER_BANS_PIN = '5f898c65dc78fa2ee79e1c31c034a96fd452b0a2234ac3e2d5c820a7762851d6'

# Each entry was reviewed against the archived definition and one original article slot.
READINGS = {
    1661: (9088, 0, 'Agency acting on behalf of others. Агентство from агент, from Latin agens and agere, retains аг-.'),
    2782: (281469, 0, 'Adjective specifically relating to декламация. Latin declamatio from declamare contains clamare, kept as клам-.'),
    3130: (227979, 0, 'The quality of being креативный. The source traces creativus to creare, with кре- retained.'),
    462: (283176, 0, 'Adjective relating to an intervention. The source explicitly segments Latin inter- in intervenire, preserved as интер-.'),
    1082: (283176, 0, 'The same adjective independently preserves Latin venire via intervenire and интервенция. The Russian branch retains вен-.'),
    12758: (292247, 0, 'Adjective relating to провокация. The source traces provocatio to provocare and explicitly identifies vocare, retained as вок-.'),
    12043: (295886, 0, 'Adjective meaning related to text. The source traces текст to Latin textus and texere, with текс- retained. The separate containing-text reading remains outside this decision.'),
    12342: (279192, 0, 'Adjective relating to a vacuum. Вакуум is explicitly from Latin vacuum, and the adjective retains вак-.'),
    5823: (12057, 0, 'Laboratory technician. Labor + -ant retains the established Labor- branch in this occupational reading.'),
    8074: (697502, 0, 'Negative attitude or characteristic. Negativ + -ität retains the established German Negativ- branch.'),
    11290: (437734, 0, 'Adjective meaning relating to structure. The article identifies French structurel and German Struktur, both retaining the established structur-/struktur- branch.'),
    3788: (143498, 0, 'Person in a position of rank. Digno + -atario preserves dign-, from Latin dignus.'),
    3996: (481898, 0, 'Adjective relating to existence or awareness of existing. Existencia + -al retains the exist- of Latin exsistere/existere through existir.'),
    3999: (481900, 0, 'Adjective relating to existentialism, formed from existencial + -ista, retaining exist- through existencia and existir.'),
    4132: (998205, 0, 'Adjective relating to iron. The original article derives it from Latin ferrum, with exact ferr- continuity.'),
    5347: (462650, 0, 'The quality of being heterogeneous. The article segments Greek heteros in heterogenes and supplies the Spanish formation heterogéneo + -idad.'),
    784: (13626, 0, 'Change in position with time. The article explicitly identifies Latin movere and the word retains mov-.'),
    8379: (964532, 0, 'Adjective relating to nutrition. Nutrición + -al carries nutr- from Latin nutritio and nutrire.'),
    8376: (87243, 0, 'Adjective capable of nourishing. Nutrir + -ivo; Latin nutrire supplies the unchanged nutr-.'),
    307: (152217, 0, 'The action of operating a pedal. Pedalear + -eo keeps pedal-, from pedal, ultimately Latin pedalis and pes, pedis.'),
    9294: (962545, 0, 'Adjective or person bringing goods or customs in from abroad. Importar + -dor; Latin importare contains portare, retained as port-.'),
    10152: (887526, 0, 'Adjective relating to salt. Sal + -ino keeps sal-, from Latin sal.'),
    876: (889116, 0, 'Action or result of giving consent. Consentir + -miento; Latin consentire contains sentire and the reading keeps sent-.'),
    11017: (90548, 0, 'Relating to a public spectacle. Espectáculo + -ar contains spec- through Latin spectaculum and spectare.'),
    12027: (375575, 0, 'Situating something in its context. Contextual + -izar retains tex- through contexto, Latin contextus and contexere.'),
    12728: (958517, 0, 'Adjective meaning evocative. Evocar + -dor preserves voc- through Latin evocare, from vocare.'),
    12727: (502718, 0, 'Adjective meaning provoking or inciting. Provocar + -dor preserves voc- through Latin provocare, from vocare.'),
    3042: (133571, 0, 'A legal body constituted by its members. Körper + -schaft follows corpus, corporis through documented Middle High German korper/körper, including the collective-body reading.'),
    3419: (67677, 0, 'The organized computer-database reading. Datum contributes Dat-en-, with the same documented data stem as the already admitted Datensammlung.'),
    1302: (95340, 0, 'Making something easier. Fácil + -itar keeps the existing Spanish fácil- correspondence, from Latin facilis, linked to facere.'),
    7671: (182020, 0, 'The action or result of making modern. Modernizar + -ción has the same branch as modernizador through moderno and Latin modernus.'),
    7723: (60034, 0, 'Action or result of notifying someone of a fault. Amonestar + -ción preserves the same admonition branch and mon- as amonestador.'),
}

READING_SUPPLEMENTS = {
    3042: ['https://www.duden.de/rechtschreibung/Koerper'],
    3419: ['https://www.duden.de/rechtschreibung/Datum'],
    1302: ['https://dle.rae.es/f%C3%A1cil'],
    7671: ['https://dle.rae.es/moderno'],
    7723: ['https://dle.rae.es/amonestar'],
}

SPANISH_EXCLUSION_SLOTS = {
    ('et11:element:ferr', 'es', 'herropea'): (972692, (0,), 'Traba o trabón puesto a las caballerías.'),
    ('et11:element:ferr', 'es', 'harropea'): (972693, (0,), 'Traba o trabón puesto a las caballerías.'),
    ('et11:element:regul', 'es', 'reja'): (886592, (0, 1), 'Instrumento de hierro'),
}

BOUNDARIES = {
    12901: ('held', 'The governing or established order reading of режим is attested. The historical régime ← regimen path still needs an authorized reg → реж correspondence.', []),
    12902: ('held', 'The adjective relates to режим, so its formative base depends on the same unresolved reg → реж correspondence.', []),
    13033: ('held', 'A Salvadoran court transcription describes a panero who sells bread, but one coordinate construction also permits the bread-lover reading. The academic sources differentiate bread-lover, container and panadero; exact occupational sense remains ambiguous.', [
        'https://www.jurisprudencia.gob.sv/DocumentosBoveda/D/1/2020-2029/2020/01/E3F01.PDF#page=16',
        'https://temporalweb.asale.org/diccionario-estudiante/panero',
        'https://academia.org.do/2018/03/27/concurrencia-de-libertades-y-restricciones-en-el-uso-de-la-lengua-espanola-discurso-de-ingreso-de-rafael-peralta-romero/',
    ]),
    13037: ('held_composite_scope_partial_replacement', 'The owner requires a dictionary to attest masculine panificador as a bread-making device. DLE records a person and feminine panificadora as an establishment. The manufacturer attests the feminine appliance name. The existing baker reading remains active.', [
        'https://dle.rae.es/panificador',
        'https://www.moulinex.es/instrucciones-de-uso/coccion-electrica/panificadora/pain-et-tresors/csp/7211003704',
    ]),
    13161: ('admitted_owner_authority', 'The pinned owner decision accepts the exact Russian singular animal noun. The ecology glossary independently attests the animal-based meaning in the plural. The owner decision supplies the singular scope; the glossary is supplementary.', [
        'https://www.trims.edu.az/noduploads/book/quot-biologiya-quot-biologiya-fanni-uzra-7-ci-sinif-ucun-darslik-2-ci-hissa.pdf#page=81',
    ]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def archive_scope(db, number):
    mid = f'et11:membership:{number}'
    row = db.execute("""SELECT id,family,language,word,lexeme_id,sense_id,model_id,status,
        json_extract(payload,'$.gloss') AS gloss FROM archival_diagnostic
        WHERE id=? AND split='development'""", (mid,)).fetchone()
    require(row is not None, f'Development identity missing: {mid}')
    return dict(row)


def gate_rows(db):
    original = [json.loads(row[0]) for row in db.execute('SELECT payload FROM stage642_prior_gate_crosswalk_v2')]
    pending = {(r['query'], r['language'], r['word']): r for r in original if not r['links']}
    require(len(original) == 423 and len(pending) == 206, 'Wrong Gate v2 prior-hold population')
    return pending


def extract_articles(inputs, requests):
    articles = {}
    for language, path in inputs.items():
        require(sha(path) == RAW_PINS[language], f'Dictionary checksum mismatch: {language}')
        wanted = {line for lang, line in requests if lang == language}
        with gzip.open(path, 'rb') as stream:
            for line, raw in enumerate(stream, 1):
                if line in wanted:
                    articles[language, line] = (json.loads(raw), {
                        sha256(raw).hexdigest(), sha256(raw.rstrip(b'\r\n')).hexdigest(),
                    }, sha256(raw).hexdigest())
                    wanted.remove(line)
                    if not wanted:
                        break
        require(not wanted, f'Original dictionary lines missing: {language}')
    return articles


def raw_reading(scope, line, slot, gate, articles):
    lang, word = scope['language'], scope['word']
    routes = [loc for loc in gate['normalized_original_article_locators']
              if loc[:3] == [lang, RAW_PINS[lang], line]]
    require(len(routes) == 1, f'Ambiguous original route: {word}')
    route = routes[0]
    article, hashes, _ = articles[lang, line]
    require(route[3] in hashes and (article['lang_code'], article['word']) == (lang, word), f'Original route mismatch: {word}')
    sense = article['senses'][slot]
    etymology = article.get('etymology_texts', article.get('etymology_text'))
    require(scope['gloss'] in sense.get('glosses', []) and not (sense.get('form_of') or sense.get('alt_of'))
            and etymology, f'Archived reading or etymology mismatch: {word}')
    return article['pos'], {'source_locus': [*route, slot], 'source_sense_sha256': digest(sense),
                            'glosses': sense['glosses'], 'etymology': etymology}


def key_for(scope):
    return scope['family'].replace(':family:', ':element:'), scope['language'], scope['word']


def member_records(db, scope, pos, proof, authority):
    mid, f, lang, word = (scope[k] for k in ('id', 'family', 'language', 'word'))
    require(not db.execute('SELECT 1 FROM effective_decision WHERE family=? AND language=? AND word=?', (f, lang, word)).fetchone(),
            f'Existing base authority at {mid}')
    require(not db.execute('''SELECT 1 FROM owner_decision o JOIN owner_entry e ON e.id=o.entry_id
        WHERE o.family_id=? AND e.language=? AND e.word=?''', (f, lang, word)).fetchone(), f'Existing owner authority at {mid}')
    require(not db.execute('''SELECT 1 FROM stage642_current_decision_status WHERE status LIKE 'excluded%'
        AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.language')=? AND json_extract(payload,'$.word')=?''',
        (f, lang, word)).fetchone(), f'Existing exclusion at {mid}')
    require(not db.execute('SELECT 1 FROM stage642_experimental_membership WHERE id=? OR (family=? AND sense_id=?)',
        (mid, f, scope['sense_id'])).fetchone(), f'Existing sense at {mid}')
    record = {'scope': scope, 'authority': authority, **proof}
    eid = 's642:post-gate-evidence:' + digest(record)
    evidence = {'id': eid, 'family': f, 'language': lang, 'word': word, 'kind': 'exact_development_review', 'record': record}
    decision = {'status': 'admitted_experimental', 'family': f, 'language': lang, 'word': word,
                'membership_id': mid, 'evidence_ids': [eid], 'reason': proof['reason'], 'authority': authority}
    decision['id'] = 's642:decision:' + digest(decision)
    loci = [proof['source_locus']] if 'source_locus' in proof else []
    membership = {'id': mid, 'family': f, 'language': lang, 'word': word, 'lexeme_id': scope['lexeme_id'],
                  'sense_id': scope['sense_id'], 'lexical_head_id': 'archive:' + scope['lexeme_id'], 'pos': pos,
                  'gloss': scope['gloss'], 'canonical_id': None, 'decision_id': decision['id'], 'evidence_ids': [eid],
                  'source_loci': loci, 'source_aliases': [], 'archive_scope_lineage': mid, 'archive_group': scope['model_id'],
                  'frequency_state': 'unassessed', 'model_state': 'unassessed', 'production': False}
    return membership, decision, evidence


def read_owner_inputs(owner, bans_path):
    require(sha(owner) == OWNER_PIN and sha(bans_path) == OWNER_BANS_PIN, 'Owner source-lock mismatch')
    records = {r['id']: r for r in map(json.loads, gzip.decompress(owner.read_bytes()).splitlines()) if r.get('owner_decision')}
    bans = json.loads(bans_path.read_bytes())
    restrictions = {(f'et11:element:{r["family"]}', r['language'], word): r
                    for r in bans if r['verdict'] == 'exclude' for word in r['words']}
    return records, restrictions


def plan(db, inputs, owner, bans_path):
    pending = gate_rows(db)
    owners, restrictions = read_owner_inputs(owner, bans_path)
    scopes = {number: archive_scope(db, number) for number in READINGS.keys() | BOUNDARIES.keys()}
    requests = {(scopes[n]['language'], row[0]) for n, row in READINGS.items()}
    requests.update(('es', row[0]) for row in SPANISH_EXCLUSION_SLOTS.values())
    requests.update({('es', 892993), ('es', 892994)})
    articles = extract_articles(inputs, requests)
    pack, reviews, boundaries = [], {}, []
    for n, (line, slot, reason) in sorted(READINGS.items()):
        scope = scopes[n]
        key = key_for(scope)
        require(scope['status'] == 'derivative_working_only' and scope['id'] in pending[key]['unmatched_known_scope_ids']
                and key not in restrictions and scope['id'] not in owners, f'Scope not eligible for review: {n}')
        pos, witness = raw_reading(scope, line, slot, pending[key], articles)
        if n in READING_SUPPLEMENTS:
            witness['supplementary_sources'] = READING_SUPPLEMENTS[n]
        m, d, e = member_records(db, scope, pos, {**witness, 'reason': reason}, 'locked_original_dictionary')
        pack.append((m, d, e))
        reviews[key] = {'status': 'linked_reviewed_reading', 'membership_id': m['id'], 'sense_id': m['sense_id'],
                        'evidence_id': e['id'], 'remaining_senses_not_certified': True}
    for n, (status, reason, urls) in sorted(BOUNDARIES.items()):
        scope = scopes[n]
        mid = scope['id']
        require(db.execute('SELECT 1 FROM stage642_current_membership_queue WHERE id=?', (mid,)).fetchone(), f'Boundary is outside the frozen queue: {mid}')
        row = {'scope': scope, 'status': status, 'reason': reason, 'sources': urls, 'owner_record': owners.get(mid)}
        if n == 13033:
            witnesses = []
            for line in (892993, 892994):
                article, _, pin = articles['es', line]
                require(article['word'] == scope['word'] and article['lang_code'] == 'es', 'Panero source identity differs')
                witnesses.append({'source_sha256': RAW_PINS['es'], 'line': line, 'raw_sha256': pin,
                                  'pos': article['pos'], 'glosses': [sense.get('glosses', []) for sense in article['senses']]})
            row['original_articles'] = witnesses
        if status == 'admitted_owner_authority':
            owner_record = owners[mid]
            require(owner_record['owner_decision'] == 'accept' and
                    all(owner_record[key] == scope[key] for key in ('family', 'language', 'word', 'lexeme_id', 'sense_id')), 'Owner scope mismatch')
            m, d, e = member_records(db, scope, 'noun', {'owner_record': owner_record, 'owner_file_sha256': OWNER_PIN,
                                     'reason': reason, 'supplementary_sources': urls}, 'exact_owner_decision')
            row['membership_id'] = m['id']
            row['evidence_id'] = e['id']
            pack.append((m, d, e))
        boundaries.append(row)
    for key, rule in sorted(restrictions.items()):
        if key in pending:
            slots = re.findall(r'(\d+):(\d+)', rule['reading'])
            if key in SPANISH_EXCLUSION_SLOTS:
                line, exact_slots, gloss = SPANISH_EXCLUSION_SLOTS[key]
            elif len(slots) == len(rule['words']):
                line, slot = map(int, slots[rule['words'].index(key[2])])
                exact_slots, gloss = (slot,), None
            else:
                continue
            routes = [loc for loc in pending[key]['normalized_original_article_locators'] if loc[2] == line]
            require(len(routes) == 1, f'Owner exclusion route differs: {key}')
            if gloss:
                article, hashes, _ = articles[key[1], line]
                require(routes[0][3] in hashes and article['word'] == key[2] and article['lang_code'] == key[1]
                        and article['senses'][exact_slots[0]]['glosses'][0].startswith(gloss), f'Owner reading differs: {key}')
            reviews[key] = {'status': 'owner_excluded_exact_reading', 'owner_record': rule,
                            'source_loci': [[*routes[0], slot] for slot in exact_slots], 'owner_file_sha256': OWNER_BANS_PIN,
                            'remaining_senses_not_certified': True}
    return pack, reviews, boundaries


def apply(base, output, folder, inputs, owner, bans_path):
    base_pin = sha(base)
    require(base_pin in BASE_PINS and not output.exists(), 'Gate v2 source-lock mismatch or output exists')
    with closing(sqlite3.connect(base.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        pack, reviews, boundaries = plan(db, inputs, owner, bans_path)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target = Path(tmp) / 'candidate.sqlite'
        shutil.copyfile(base, target)
        with closing(sqlite3.connect(target)) as db, db:
            db.execute('PRAGMA foreign_keys=ON')
            before = dict(db.execute('SELECT id,payload FROM stage642_model_frequency_handoff'))
            norm = list(db.execute('SELECT * FROM effective_decision ORDER BY 1'))
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE stage642_postgate_boundary(id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            db.execute('CREATE TABLE stage642_postgate_intake(query TEXT, language TEXT, word TEXT, payload TEXT NOT NULL, PRIMARY KEY(query,language,word))')
            for m, d, e in pack:
                db.execute('INSERT INTO stage642_membership_evidence VALUES (?,?)', (e['id'], canonical(e)))
                db.execute('INSERT INTO stage642_membership_decision VALUES (?,?,?)', (d['id'], d['status'], canonical(d)))
                db.execute('INSERT INTO stage642_experimental_membership VALUES (?,?,?,?,?,?,?,?,?)',
                           (*(m[k] for k in ('id', 'family', 'language', 'word', 'lexeme_id', 'sense_id', 'lexical_head_id', 'decision_id')), canonical(m)))
            db.executemany('INSERT INTO stage642_postgate_boundary VALUES (?,?)', [(r['scope']['id'], canonical(r)) for r in boundaries])
            db.executemany('INSERT INTO stage642_postgate_intake VALUES (?,?,?,?)', [(*key, canonical(r)) for key, r in sorted(reviews.items())])
            queue_sql = db.execute("SELECT sql FROM sqlite_master WHERE name='stage642_current_membership_queue'").fetchone()[0]
            db.execute(queue_sql.replace('stage642_current_membership_queue', 'stage642_gate_v2_membership_queue', 1))
            db.execute('DROP VIEW stage642_current_membership_queue')
            db.execute("""CREATE VIEW stage642_current_membership_queue AS
                SELECT q.id,CASE WHEN json_extract(r.payload,'$.status')='admitted_owner_authority'
                THEN 'admitted_owner_authority' ELSE q.status END AS status,q.payload,q.current_correction
                FROM stage642_gate_v2_membership_queue q LEFT JOIN stage642_postgate_boundary r USING(id)""")
            db.execute("""CREATE VIEW stage642_current_intake_disposition_v3 AS
                SELECT d.query,d.language,d.word,CASE WHEN r.payload IS NULL THEN d.payload
                ELSE json_set(d.payload,'$.post_gate_exact_review',json(r.payload)) END AS payload
                FROM stage642_current_intake_disposition_v2 d LEFT JOIN stage642_postgate_intake r USING(query,language,word)""")
            after = dict(db.execute('SELECT id,payload FROM stage642_model_frequency_handoff'))
            require(len(after) == len(before) + len(pack) and all(after.get(i) == p for i, p in before.items()), 'Previous handoff changed')
            require(list(db.execute('SELECT * FROM effective_decision ORDER BY 1')) == norm, 'Normative layer changed')
            require(db.execute('SELECT COUNT(*) FROM stage642_current_intake_disposition_v3').fetchone() == (1322,), 'Intake population changed')
            require(db.execute('PRAGMA foreign_key_check').fetchall() == [] and db.execute('PRAGMA quick_check').fetchall() == [('ok',)], 'SQLite integrity failure')
        require(sha(base) == base_pin, 'Original Gate v2 changed')
        target.replace(output)
    folder.mkdir(parents=True, exist_ok=True)
    export(output, folder)
    receipt = {'base_sha256': base_pin, 'output_sha256': sha(output), 'active_experimental_memberships': len(after),
               'reviewed_intake_pairs': len(reviews), 'intake_pairs_still_unresolved': 206 - len(reviews),
               'owner_negative_readings_reconciled': sum(r['status'] == 'owner_excluded_exact_reading' for r in reviews.values()),
               'production': False, 'complete': False, 'independent_scope_results_applied': 0}
    result = {'receipt': receipt, 'memberships': [m for m, _, _ in pack], 'decisions': [d for _, d, _ in pack],
              'evidence': [e for _, _, e in pack], 'boundary_reviews': boundaries,
              'intake_reviews': [dict(zip(('query', 'language', 'word'), key), **r) for key, r in sorted(reviews.items())]}
    (folder / 'stage642-postgate-delta.json').write_bytes((canonical(result) + '\n').encode())
    print(json.dumps(receipt, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'output', 'handoff', 'de', 'ru', 'es', 'owner'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    apply(args.base.resolve(), args.output.resolve(), args.handoff,
          {'de': args.de, 'ru': args.ru, 'es': args.es}, args.owner, Path(__file__).with_name(OWNER_BANS))


if __name__ == '__main__':
    main()

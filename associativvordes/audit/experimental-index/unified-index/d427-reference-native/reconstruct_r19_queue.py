"""Reconstruct the outstanding R19 routes from published decisions (R21–R105)."""

import ast
import gzip
import hashlib
import json
from pathlib import Path

from review_candidate_profiles import evaluate

HERE = Path(__file__).resolve().parent
ARCHIVE_SHA256 = {
    'r21-routes.json.gz': 'dd86dfa8ff23f5f8e0d4a824085d78eaf4ed1341acfd7395366e3e3814c8dc61',
    'r24-semantic-routes.json.gz': 'f52c4f32e60684c7b0b0ce5e319d354b4e70f2142dd34e3b8504cf7fb9329a8e',
}


def archive(name):
    raw = (HERE / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE_SHA256[name]:
        raise ValueError(f'Unexpected archived data: {name}')
    return json.loads(gzip.decompress(raw))


def literal(filename, name):
    tree = ast.parse((HERE / f'{filename}.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == name
                                               for target in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(f'Missing archived decision table: {filename}.{name}')


def reconstruct():
    source = archive('r21-routes.json.gz')['pairs']
    rows = {(row['target'], row['source_language'], row['source_form']): row for row in source}
    if len(source) != 287 or len(rows) != len(source):
        raise ValueError('Expected all 287 distinct R19 routes')
    pending = {key for key, row in rows.items()
               if row['current_disposition'] == 'individual_source_sense_review_outstanding'}
    checkpoints = {}

    def checkpoint(revision, expected):
        if len(pending) != expected:
            raise ValueError(f'R{revision}: {len(pending)} open routes, expected {expected}')
        checkpoints[f'R{revision}'] = expected

    def close_targets(targets):
        pending.difference_update(key for key in tuple(pending) if key[0] in targets)

    def close_pairs(pairs):
        pending.difference_update(pairs)

    def close_words(targets, language, words):
        close_pairs((target, language, word) for target in targets.split() for word in words.split())

    r24 = {
        target for target, decision in archive('r24-semantic-routes.json.gz')['r24'].items()
        if decision['disposition'].startswith(('type3_procedure_passed', 'existing_methodology_word'))
    }
    r24_resolved = {key for key in rows if key[0] in r24}
    close_targets(r24)
    close_words('05254795-n','la','pīlum')
    checkpoint(24,182)
    close_words('15236859-n','la','autumnus')
    close_words('01771535-v','la','sentīre')
    close_words('05245906-n','grc','πῶρος')
    close_words('07570720-n','la','alimentum')
    checkpoint(26,180)
    close_targets([r[0] for r in literal('r29_sense_routes','cases')])
    checkpoint(29,162)
    close_targets(literal('r30_reference_routes','defs'))
    checkpoint(30,159)
    close_targets([r[0] for r in literal('r31_scope_routes','rows')[:7]])
    checkpoint(31,147)
    # r32 exact artist sources
    close_words('09812338-n','it','artista')
    checkpoint(32,146)
    close_words('08276720-n 04146050-n','la','schola')
    close_words('13593219-n 13733402-n','la','facere faciō factor factus')
    close_words('02387486-v','la','educāre')
    close_words('10140314-n','la','gubernator')
    checkpoint(33,134)
    for r in literal('r34_exact_source_senses','data'):
        if r[5] == 'pass':
            close_targets({r[0]})
        if r[5] == 'reopen':
            pending.update(key for key in r24_resolved if key[0] == r[0])
    checkpoint(34,130)
    close_words('02743547-n','la','artem')
    checkpoint(35,129)
    close_words('04076713-n','la','monumentum monēre')
    close_words('08600443-n','la','monumentum moneō monēre')
    close_words('11420831-n','la','spectrum')
    close_words('10140314-n','grc','κυβερνήτης')
    close_words('05821246-n','la','exceptiō')
    close_words('04933544-n','la','constitutio')
    close_words('04836268-n 07484547-n','la','ambitiō')
    checkpoint(36,118)
    close_words('09893191-n 10298912-n','la','caput')
    close_words('09820263-n','grc','ἀθλέω ἀθλητής')
    close_words('00364629-v','fr','pasteuriser')
    close_words('00404642-v 00710005-v 01651444-v 02432530-v 02448185-v','la-med','organizō')
    close_words('01158872-v','it','utilizzare')
    close_words('01728840-v','it','improvvisare improvviso')
    close_words('01728840-v','la','improvisus')
    close_words('00996328-v','la','ēmendāre')
    checkpoint(37,103)
    close_words('00183505-n','la','voveo voveō')
    close_words('02242464-v','la','vēndere')
    checkpoint(39,100)
    close_targets([r[0] for r in literal('r40_alternate_witness','labels')])
    close_pairs(('07601809-n',l,x) for l,x in [('grc','κάλαμος'),('la','canamella'),('la-lat','calamellus')])
    checkpoint(40,90)
    close_words('00765649-v','la','hortor exhortor horior')
    checkpoint(41,87)
    close_targets([r[0] for r in literal('r42_precise_alternatives','cases')])
    checkpoint(42,80)
    close_words('14543231-n','la','minax mināx')
    close_words('14543231-n','la-vul','minācia')
    close_pairs(('07601809-n',l,'caramelo') for l in ('es','pt','roa-opt'))
    close_words('06304671-n','grc','λαμβάνω συλλαμβάνω')
    close_words('08248157-n','grc','ὀρχέομαι ὀρχοῦμαι')
    close_words('02388403-v','la','educāre')
    checkpoint(43,69)
    close_words('01143838-v','la-lat','captiāre')
    close_words('04836268-n 07484547-n','la','ambiō')
    checkpoint(45,66)
    close_words('14543231-n','la','minor minārī')
    checkpoint(46,64)
    close_words('05245906-n','grc','πόρος')
    checkpoint(47,63)
    for lang, word in [('grc', 'ὄργανον'), ('la', 'organum')]:
        close_words('00404642-v 00710005-v 01651444-v 02432530-v 02448185-v', lang, word)
    checkpoint(48,53)
    reopened_donors = literal('r49_membership_correction', 'addback')
    pending.update(key for key, row in rows.items()
                   if row['current_disposition'] == 'previous_witness_reviewed'
                   and row['source_form'] in reopened_donors)
    pending.update(('07601809-n', language, 'caramelo') for language in ('es', 'pt', 'roa-opt'))
    checkpoint(49,64)
    close_pairs(r[:3] for r in literal('r51_named_boundaries','cases'))
    checkpoint(51,55)
    close_pairs(('07601809-n',l,'caramelo') for l in ('es','pt','roa-opt'))
    checkpoint(53,52)
    close_words('06156752-n 06514093-n','grc','ἱστορία ἱστορίᾱ')
    close_words('06156752-n 06514093-n','la','historia')
    close_words('06057539-n','grc','ἀνατομία')
    close_words('06057539-n','la','anatomia')
    close_words('03104594-n','la','coopia cōpia')
    close_words('09892693-n','la','caput')
    checkpoint(55,41)
    close_targets([r[0] for r in literal('r56_extended_word_senses','cases')])
    checkpoint(56,34)
    close_words(' '.join(literal('r57_same_art_family','ts')),'la','artem')
    checkpoint(57,32)
    close_words('10483530-n','grc','προφήτης')
    close_words('10483530-n','la','prophēta')
    close_words('06740402-n 07326557-n','itc-ola','caussa')
    close_words('10296832-n','grc','μάρτυρ μάρτυς')
    close_words('06304671-n','grc','συλλαβή')
    close_words('06264398-n','it','posta posto')
    close_words('06264398-n','la','postus')
    checkpoint(58,22)
    close_words('08248157-n','grc','ὀρχήστρα')
    checkpoint(61,21)
    close_pairs(r[:3] for r in literal('r63_current_vs_ancestor','rows'))
    checkpoint(63,18)
    close_words('08374049-n','la','colō colōnus')
    checkpoint(64,16)
    close_words('05254795-n','la','pilus')
    checkpoint(69,15)
    close_words('07092592-n','la','poesis')
    checkpoint(70,14)
    close_words('07326557-n','la','causa')
    checkpoint(71,13)
    close_words('10296832-n','la-ecc','martyr')
    checkpoint(86,12)
    close_words('06057539-n','grc','ἀνατομή')
    checkpoint(87,11)
    close_pairs(r[:3] for r in literal('r90_preexisting_direct_cultural_designations','cases'))
    checkpoint(90,9)
    close_words('00901103-v 00772967-v','la','praesentāre')
    checkpoint(97,7)
    close_words('09892831-n','la','caput')
    checkpoint(98,6)
    close_words('06304671-n','la','syllaba')
    checkpoint(100,5)

    original_tail = [rows[key] for key in sorted(pending)]
    cases = json.loads((HERE / 'r105-causa-review.json').read_text(encoding='utf-8'))
    for review in evaluate(cases):
        case = review['case']
        decision = case['r19_source']
        key = case['target'], decision['donor_language'], decision['donor_form']
        if (key not in pending or rows[key]['original_source_ids'] != decision['source_ids']
                or review['result']['status'] != 'earlier_type_3'):
            raise ValueError(f'Invalid R105 continuation: {key}')
        pending.remove(key)
    checkpoint(105, 4)
    return {
        'counts': checkpoints,
        'r100_open_routes': [route(row) for row in original_tail],
        'r105_open_routes': [route(rows[key]) for key in sorted(pending)],
    }


def route(row):
    return {field: row[field] for field in ('target', 'source_language', 'source_form', 'original_source_ids')}


if __name__ == '__main__':
    print(json.dumps(reconstruct(), ensure_ascii=False, indent=2))

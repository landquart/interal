"""Regenerate the reviewed lexical allocations from the pinned original corpora."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
LEXIK = 'a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23'
LIFCACH = '552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2'
REVIEWS = {
    # The lemma/POS is the unit of allocation. Polysemous readings retain
    # their own IDs and no sense-specific IPM is inferred.
    'fr': {
        'sonore': ('ADJ', 'sound-producing adjective'),
        'sonnet': ('NOUN', 'poetry noun, separate from the proper name'),
        'sonnerie': ('NOUN', 'ringing noun'),
        'saler': ('VERB', 'salt verb, separate from the proper name'),
        'salière': ('NOUN', 'salt-container noun'),
        'fer': ('NOUN', 'metal noun and its extensions, separate from other POS'),
        'règlement': ('NOUN', 'rule/settlement noun'),
        'régulier': ('ADJ', 'rule-derived adjective, separate from the noun row'),
        'agir': ('VERB', 'act verb, separate from the noun row'),
    },
    'es': {
        'salar': ('V', 'salt verb, separate from the salt-flat noun'),
        'salero': ('N', 'salt-container noun and lexical extensions'),
        'son': ('N', 'sound noun, separate from inflected ser'),
        'sonoro': ('AJ', 'sound adjective'),
        'soneto': ('N', 'poetry noun'),
        'libertad': ('N', 'liberty noun'),
        'formal': ('AJ', 'form adjective'),
        'fluir': ('V', 'flow verb, separate from the nominalized row'),
        'reglar': ('V', 'regulation verb'),
        'salario': ('N', 'remuneration noun'),
        'dentista': ('N', 'profession noun, separate from the adjective row'),
        'agente': ('N', 'agent noun, several senses within the lexeme'),
    },
}


def checksum(path):
    with path.open('rb') as data:
        return hashlib.file_digest(data, 'sha256').hexdigest()


def lexik(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t', quoting=csv.QUOTE_NONE)
        for row in reader:
            if row['lemme'] in REVIEWS['fr']:
                yield reader.line_num, row['id_lemme'], row['lemme'], row['upos'], Decimal(row['freq_wikipedia'] or 0)


def lifcach(path):
    with ZipFile(path) as archive, archive.open(archive.namelist()[0]) as source:
        reader = csv.reader(io.TextIOWrapper(source, encoding='cp1252', newline=''))
        next(reader)
        total = Decimal(next(reader)[2].replace(',', ''))
        for lemma, pos, count, *_ in reader:
            if lemma in REVIEWS['es']:
                yield reader.line_num, f'{lemma}#{pos}', lemma, pos, Decimal(count.replace(',', '')) * 1_000_000 / total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('lexik', type=Path)
    parser.add_argument('lifcach', type=Path)
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text())
    output = []
    for language, path, digest, extract, source, field in (
        ('fr', args.lexik, LEXIK, lexik, 'fr/lexik.wikipedia.lemma.cleaned_ipm6.json', 'freq_wikipedia'),
        ('es', args.lifcach, LIFCACH, lifcach, 'es/lifcach_1.1_all.lemma.cleaned_ipm6.json', 'count/451339902*1000000'),
    ):
        if checksum(path) != digest:
            raise ValueError(f'Raw corpus checksum mismatch: {path.name}')
        raw_rows = {}
        for line, raw_id, lemma, pos, ipm in extract(path):
            if pos == REVIEWS[language][lemma][0] and ipm > 0:
                if lemma in raw_rows:
                    raise ValueError(f'Ambiguous raw lemma/POS: {lemma}')
                raw_rows[lemma] = (line, raw_id, pos, ipm)
        if raw_rows.keys() != REVIEWS[language].keys():
            raise ValueError(f'Missing reviewed {language} lemmas: {REVIEWS[language].keys() - raw_rows.keys()}')
        for lemma, (line, raw_id, pos, raw_ipm) in sorted(raw_rows.items()):
            [decision] = [d for d in snapshot['decisions'] if d.get('establishesLinguisticMembership') and
                          d['familyId'] and d['scope']['language'] == language and d['lexeme'] == lemma]
            [observation] = [o for o in decision['frequency']['observations'] if o['sourceId'] == source]
            [match] = [m for m in observation['matches'] if m['spelling'] == lemma]
            aggregate = Decimal(str(match['ipm']))
            # The processing logs at 2.2 verify the cleaned aggregate at six
            # decimal places. Preserve the raw figure separately and use the
            # documented publication precision for the corpus allocation.
            contribution = raw_ipm.quantize(Decimal('0.000001'))
            if not 0 < contribution <= aggregate:
                raise ValueError(f'Allocation exceeds published row: {lemma}')
            output.append(dict(sourceId=source, sourceSHA256=observation['sourceSHA256'],
                               language=language, lemma=lemma, spelling=lemma, pos=pos,
                               lexemeId=decision['lexemeId'], senseId=None, rank=match['rank'],
                               relation='canonical', ipm=[float(contribution)]*2,
                               locator=dict(line=line, rawId=raw_id, field=field),
                               provenance=dict(rawSHA256=digest, rawIPM=str(raw_ipm),
                                               lexicalReview=REVIEWS[language][lemma][1],
                                               identitySources=[s['id'] for s in decision['identity']['sources']])))
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

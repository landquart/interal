"""Independently verify shipped-list matching and F/P with Decimal."""
import argparse
import hashlib
import json
import unicodedata
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIMIT = Decimal(300)
LOG_BASE = (LIMIT + 1).ln()
WEIGHT = dict(subtitles=3, normative=3, web=3, mixed=1)
ZERO = Decimal(0)
HUNDRED = Decimal(100)


def unique_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def normalized(word):
    return unicodedata.normalize('NFC', word)


def f(ipm):
    return HUNDRED if ipm is None or ipm >= LIMIT else (1 + ipm).ln() * HUNDRED / LOG_BASE


def check_scores(cases):
    maximum_error = ZERO
    for case in cases:
        frequency = case['frequency']
        grouped = defaultdict(list)
        for row in frequency['observations']:
            grouped[row['category']].append(row['ipm'])
        denominator = sum(WEIGHT[k] for k in grouped)
        bounds = []
        for side in range(2):
            weighted = ZERO
            for category, rows in grouped.items():
                values = [row[side] for row in rows]
                ipm = None if None in values else sum(values, start=ZERO) / len(values)
                weighted += f(ipm) * WEIGHT[category]
            bounds.append(weighted / denominator)
        pairs = list(zip(bounds, frequency['interval']))
        if 'association' in case:
            assoc = case['association']
            pairs.extend((a * b / 100, p) for a, b, p in zip(assoc['A'], bounds, assoc['P']))
        maximum_error = max(maximum_error, *(abs(expected - actual) for expected, actual in pairs))
    if maximum_error > Decimal('1e-10'):
        raise AssertionError(f'Frequency/probability mismatch: {maximum_error}')
    return maximum_error


def check_rows(snapshot, directory):
    lock = json.loads((HERE / 'source-lock.json').read_text())
    cases = [row for row in snapshot['decisions'] if row.get('establishesLinguisticMembership')]
    asked = defaultdict(list)
    for case in cases:
        for observation in case['frequency']['observations']:
            asked[observation['sourceId']].append((case['scope']['lemma'], observation))
    counts = dict(TP=0, FP=0, FN=0, TN=0, wrong_ipm=0, positive_lexeme_allocations=0, records=0)
    for source in lock['sources']:
        contents = (directory / source['id']).read_bytes()
        if hashlib.sha256(contents).hexdigest() != source['sha256']:
            raise AssertionError(f"Corpus checksum mismatch: {source['id']}")
        rows = json.loads(contents, object_pairs_hook=unique_pairs, parse_float=Decimal)
        if len(rows) != source['records']:
            raise AssertionError(f"Corpus row count mismatch: {source['id']}")
        counts['records'] += len(rows)
        queries = asked[source['id']]
        wanted = {normalized(word) for word, _ in queries}
        exact = defaultdict(dict)
        for rank, record in rows.items():
            [(spelling, ipm)] = record.items()
            key = normalized(spelling)
            if key in wanted:
                exact[key][rank] = (spelling, ipm)
        for word, observation in queries:
            expected = exact[normalized(word)]
            actual = {m['rank']: (m['spelling'], m['ipm']) for m in observation['matches']
                      if m['match'] == 'exact' and normalized(m['spelling']) == normalized(word)}
            counts['TP'] += bool(actual and expected)
            counts['FP'] += bool(actual and not expected)
            counts['FN'] += bool(expected and not actual)
            counts['TN'] += bool(not expected and not actual)
            counts['wrong_ipm'] += actual != expected
            for evidence in observation['evidence']:
                if evidence['ipm'][0] > 0:
                    counts['positive_lexeme_allocations'] += 1
        del rows
    if counts['FP'] or counts['FN'] or counts['wrong_ipm']:
        raise AssertionError(counts)
    return dict(**counts, precision=counts['TP'] / (counts['TP'] + counts['FP']),
                recall=counts['TP'] / (counts['TP'] + counts['FN']),
                max_absolute_FP_score_error=str(check_scores(cases)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--sources', type=Path, default=HERE.parent / 'frequency lists')
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(), parse_float=Decimal)
    print(json.dumps(check_rows(snapshot, args.sources), indent=2))


if __name__ == '__main__':
    main()

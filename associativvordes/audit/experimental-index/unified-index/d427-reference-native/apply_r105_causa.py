"""Apply the reviewed causa decision to a new copy of the active D427 index."""

import argparse
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from review_candidate_profiles import evaluate, persist


OUTSTANDING = 'individual_source_sense_review_outstanding'
RESOLVED = 'R105_verified_grounds_whole_word_type3'


def apply(source, destination):
    if destination.exists():
        raise FileExistsError(destination)
    directory = Path(__file__).parent
    prior = json.loads((directory / 'r104-whole-word-cases.json').read_text(encoding='utf-8'))
    review = evaluate(json.loads((directory / 'r105-causa-review.json').read_text(encoding='utf-8')))
    item, = review
    case = item['case']
    if item['result']['status'] != 'earlier_type_3':
        raise ValueError('type 3 has not been demonstrated by the reviewed evidence')
    route = case['r19_source']
    identity = case['target'], route['donor_language'], route['donor_form']
    published_prior = evaluate([row for row in prior if row['id'] == case['id']])

    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        temporary = Path(scratch) / 'index.sqlite'
        with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as original:
            with closing(sqlite3.connect(temporary)) as copy:
                original.backup(copy)
                copy.execute('PRAGMA foreign_keys=ON')
                before = queue(copy)
                expected = before.get(identity)
                if expected is None or json.loads(expected[3]) != route['source_ids'] or expected[-1] != OUTSTANDING:
                    raise ValueError(f'No matching open R19 source: {identity!r}')
                persist(copy, published_prior)
                persist(copy, review)
                with copy:
                    sql, = copy.execute("""
                        SELECT sql FROM sqlite_master WHERE type='view'
                        AND name='current_candidate_source_disposition'
                    """).fetchone()
                    copy.execute(sql.replace('current_candidate_source_disposition', 'r105_previous_source_status', 1))
                    copy.execute('DROP VIEW current_candidate_source_disposition')
                    copy.execute("""
                        CREATE VIEW current_candidate_source_disposition AS
                        SELECT target_synset, donor_language, donor_form, source_ids,
                               r20, disposition, current_disposition, stage1_disposition,
                               CASE WHEN (target_synset, donor_language, donor_form) = ('06740402-n', 'la', 'causa')
                                    AND latest_disposition = 'individual_source_sense_review_outstanding'
                                    THEN 'R105_verified_grounds_whole_word_type3'
                                    ELSE latest_disposition END AS latest_disposition
                        FROM r105_previous_source_status
                    """)
                    wanted = dict(before)
                    wanted[identity] = (*expected[:-1], RESOLVED)
                    if queue(copy) != wanted:
                        raise ValueError('unexpected changes in R19 route decisions')
                    if copy.execute('PRAGMA foreign_key_check').fetchone() is not None:
                        raise ValueError('foreign key check failed')
                    if copy.execute('PRAGMA integrity_check').fetchone() != ('ok',):
                        raise ValueError('integrity check failed')
        destination.hardlink_to(temporary)
    return sum(row[-1] == OUTSTANDING for row in wanted.values())


def queue(connection):
    rows = connection.execute('SELECT * FROM current_candidate_source_disposition').fetchall()
    indexed = {row[:3]: row for row in rows}
    if len(rows) != len(indexed):
        raise ValueError('duplicate R19 route ID')
    return indexed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print('R19 open routes:', apply(args.source, args.destination))

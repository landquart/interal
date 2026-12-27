"""Classify reviewed JSON cases and optionally record them in a D427 SQLite index."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from associative_candidate_selector import LANGS, select
from associative_selector_native import result_fields, store_result
from whole_word_type3 import assess


OPEN_RESULTS = {'verify_root_and_earlier_types', 'insufficient_evidence'}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def evaluate(cases):
    by_id = {}
    for case in cases:
        candidate = case.get('id')
        if not isinstance(candidate, str) or not candidate.strip() or candidate in by_id:
            raise ValueError(f'Missing or duplicate candidate ID: {candidate!r}')
        target = case.get('target')
        if not isinstance(target, str) or not target.strip():
            raise ValueError(f'Exact target is required: {candidate}')
        result = select(case)
        # Normalize tuple actions for portable JSON and stable comparisons across runs.
        by_id[candidate] = {'case': case, 'result': json.loads(canonical(result))}
        if case.get('whole_word_panel'):
            by_id[candidate]['whole_word_comparison'] = assess(case['whole_word_panel'], target, LANGS)
    return [by_id[candidate] for candidate in sorted(by_id)]


def persist(connection, review):
    """Keep earlier evidence when an open profile is resolved. Leave settled decisions intact."""
    with connection:
        connection.execute('BEGIN IMMEDIATE')
        connection.execute("""
            CREATE TABLE IF NOT EXISTS candidate_selector_review_evidence (
                candidate TEXT NOT NULL REFERENCES candidate_selector_result(candidate),
                digest TEXT NOT NULL,
                evidence TEXT NOT NULL,
                PRIMARY KEY (candidate, digest)
            ) WITHOUT ROWID
        """)
        for item in review:
            case, result = item['case'], item['result']
            candidate, target = case['id'], case['target']
            evidence = canonical(item)
            digest = hashlib.sha256(evidence.encode()).hexdigest()
            if connection.execute("""
                SELECT 1 FROM candidate_selector_review_evidence WHERE candidate=? AND digest=?
            """, (candidate, digest)).fetchone():
                continue
            registered = connection.execute("""
                SELECT target, result, full, nonfull_with_derivative,
                       primary_unknown, nonfull_derivative_check
                FROM candidate_selector_result WHERE candidate=?
            """, (candidate,)).fetchone()
            if registered is None:
                store_result(connection, case, result)
            elif registered[0] != target:
                raise ValueError(f'Candidate ID already belongs to {registered[0]}: {candidate}')
            else:
                refresh(connection, case, registered[1:], result)
            connection.execute('INSERT INTO candidate_selector_review_evidence VALUES (?, ?, ?)',
                               (candidate, digest, evidence))


def refresh(connection, case, registered, result):
    candidate = case['id']
    country = {
        lang: {'state': state, 'operands': json.loads(trace)}
        for lang, state, trace in connection.execute("""
            SELECT lang, state, primary_pos_trace FROM candidate_selector_country WHERE candidate=?
        """, (candidate,))
    }
    actions = set(connection.execute("""
        SELECT lang, job FROM candidate_selector_next_action WHERE candidate=?
    """, (candidate,)))
    planned_actions = [tuple(action) if isinstance(action, list) else ('', action)
                       for action in result['actions']]
    if registered == result_fields(result) and country == result['countries'] and actions == set(planned_actions):
        return
    if registered[0] not in OPEN_RESULTS:
        raise ValueError(f'Decision already settled: {candidate} ({registered[0]})')
    store_result(connection, case, result, refresh=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path, help='JSON array of reviewed selector cases')
    parser.add_argument('--write-to', type=Path, help='Record the review in an existing D427 SQLite index')
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding='utf-8'))
    if not isinstance(cases, list):
        parser.error('expected a JSON array of cases')
    review = evaluate(cases)
    if args.write_to:
        with sqlite3.connect(args.write_to.resolve().as_uri() + '?mode=rw', uri=True) as connection:
            connection.execute('PRAGMA foreign_keys=ON')
            persist(connection, review)
    print(canonical(review))


if __name__ == '__main__':
    main()

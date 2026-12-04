"""Merge two immutable development review packets while preserving existing authority."""

import argparse
from contextlib import closing, contextmanager
import gzip
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
from unittest.mock import patch

from apply_stage642_boundary_and_intake import BASE_PINS, require
from apply_stage642_memberships import canonical, sha
from export_stage642_handoff import export
import replay_restored_packets as restored


HERE = Path(__file__).parent
REVIEW_PIN = '5baba5578651c820c22cea34e709943f39ad8ab129bf86a6fb1158549803179f'


def key(row):
    return row['query'], row['language'], row['word']


def identity(row):
    return tuple(row[k] for k in ('id', 'family', 'language', 'word', 'lexeme_id', 'sense_id', 'archive_group'))


def packets(restored_path, current_path):
    previous, _ = restored.validate(dev=restored_path)
    require(sha(current_path) == REVIEW_PIN, 'Exact review packet hash differs')
    current = json.loads(gzip.decompress(current_path.read_bytes()))
    earlier = {m['id']: m for m in previous['memberships']}
    later = {m['id']: m for m in current['memberships']}
    overlap = set(earlier) & set(later)
    require(len(overlap) == 26 and all(identity(earlier[i]) == identity(later[i]) for i in overlap), 'Archive identity conflict')
    new = {m['id']: m for m in current['memberships'] if m['id'] not in overlap}
    expected_new = {f'et11:membership:{n}' for n in (1302, 3042, 3419, 5823, 7671, 7723, 13161)}
    require(set(new) == expected_new, 'Unexpected combined admissions')
    reviewed = {key(r) for r in previous['prior_gate_crosswalk'] if r['links']}
    bans = {key(r) for r in current['intake_reviews'] if r['status'] == 'owner_excluded_exact_reading'}
    require(not reviewed & bans and len(bans) == 9, 'Owner exclusion conflicts with another packet')
    reviewed_after = reviewed | {key(r) for r in current['intake_reviews'] if r['status'] == 'linked_reviewed_reading'}
    require(len(reviewed_after) == 311 and not reviewed_after & bans, 'Combined intake review count differs')
    return previous, current, new, reviewed_after, bans


_CONNECT = sqlite3.connect


@contextmanager
def closing_transaction(*args, **kwargs):
    with closing(_CONNECT(*args, **kwargs)) as db, db:
        yield db


def apply(base, out, handoff, restored_path, current_path):
    previous, current, new, linked, bans = packets(restored_path, current_path)
    base_pin = sha(base)
    require(base_pin in BASE_PINS and not out.exists(), 'Gate v2 source-lock mismatch or output exists')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp) / 'combined.sqlite'
        with patch.object(sqlite3, 'connect', side_effect=closing_transaction), patch.object(restored, 'BASE', base_pin):
            restored.apply(base, target, previous, [])
        with closing(sqlite3.connect(target)) as db, db:
            db.execute('PRAGMA foreign_keys=ON')
            before = dict(db.execute('SELECT id,payload FROM stage642_model_frequency_handoff'))
            normative = list(db.execute('SELECT * FROM effective_decision ORDER BY 1'))
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE stage642_combined_source_witness(membership_id TEXT, evidence_id TEXT, PRIMARY KEY(membership_id,evidence_id))')
            db.execute('CREATE TABLE stage642_combined_intake_evidence(query TEXT, language TEXT, word TEXT, payload TEXT NOT NULL, PRIMARY KEY(query,language,word))')
            db.execute('CREATE TABLE stage642_combined_boundary_review(id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            for record in current['evidence']:
                db.execute('INSERT INTO stage642_membership_evidence VALUES (?,?)', (record['id'], canonical(record)))
                db.execute('INSERT INTO stage642_combined_source_witness VALUES (?,?)', (record['record']['scope']['id'], record['id']))
            for decision in current['decisions']:
                if decision['membership_id'] in new:
                    db.execute('INSERT INTO stage642_membership_decision VALUES (?,?,?)', (decision['id'], decision['status'], canonical(decision)))
            for m in new.values():
                scope = db.execute("""SELECT id,family,language,word,lexeme_id,sense_id,model_id
                    FROM archival_diagnostic WHERE id=? AND split='development'""", (m['id'],)).fetchone()
                require(scope == identity(m), f'New archive scope differs: {m["id"]}')
                db.execute('INSERT INTO stage642_experimental_membership VALUES (?,?,?,?,?,?,?,?,?)',
                           (*(m[k] for k in ('id', 'family', 'language', 'word', 'lexeme_id', 'sense_id', 'lexical_head_id', 'decision_id')), canonical(m)))
            db.executemany('INSERT INTO stage642_combined_intake_evidence VALUES (?,?,?,?)', [(*key(r), canonical(r)) for r in current['intake_reviews']])
            db.executemany('INSERT INTO stage642_combined_boundary_review VALUES (?,?)', [(r['scope']['id'], canonical(r)) for r in current['boundary_reviews']])
            db.execute("""CREATE VIEW stage642_current_intake_disposition_v4 AS
                SELECT d.query,d.language,d.word,CASE WHEN r.payload IS NULL THEN d.payload
                ELSE json_set(d.payload,'$.post_gate_exact_review',json(r.payload)) END AS payload
                FROM stage642_current_intake_disposition_v3 d LEFT JOIN stage642_combined_intake_evidence r USING(query,language,word)""")
            queue_sql = db.execute("SELECT sql FROM sqlite_master WHERE name='stage642_current_membership_queue'").fetchone()[0]
            db.execute(queue_sql.replace('stage642_current_membership_queue', 'stage642_before_combined_boundary_queue', 1))
            db.execute('DROP VIEW stage642_current_membership_queue')
            db.execute("""CREATE VIEW stage642_current_membership_queue AS
                SELECT q.id,CASE WHEN json_extract(r.payload,'$.status')='admitted_owner_authority'
                THEN 'admitted_owner_authority' ELSE q.status END AS status,q.payload,q.current_correction
                FROM stage642_before_combined_boundary_queue q LEFT JOIN stage642_combined_boundary_review r USING(id)""")
            after = dict(db.execute('SELECT id,payload FROM stage642_model_frequency_handoff'))
            require(len(before) == 1974 and len(after) == len(before) + len(new)
                    and all(after.get(i) == p for i, p in before.items()), 'Published handoff changed')
            require(list(db.execute('SELECT * FROM effective_decision ORDER BY 1')) == normative, 'Normative layer changed')
            require(db.execute('SELECT COUNT(*) FROM stage642_current_intake_disposition_v4').fetchone() == (1322,), 'Intake population changed')
            require(db.execute('PRAGMA foreign_key_check').fetchall() == [] and db.execute('PRAGMA quick_check').fetchall() == [('ok',)], 'SQLite integrity failure')
        require(sha(base) == base_pin, 'Original Gate v2 changed')
        shutil.move(target, out)
    export(out, handoff)
    result = {'base_sha256': base_pin, 'output_sha256': sha(out), 'active_experimental_memberships': len(after),
              'retained_parallel_memberships': len(before), 'new_unique_memberships': sorted(new),
              'intake_pairs_with_reviewed_positive_readings': len(linked), 'intake_pairs_with_exact_owner_restrictions': len(bans),
              'original_206_pairs_still_open': 423 - len(linked) - len(bans), 'complete': False, 'production_changed': False}
    (handoff / 'stage642-combined-review-receipt.json').write_bytes((canonical(result) + '\n').encode())
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--handoff', type=Path)
    parser.add_argument('--restored', type=Path, default=HERE / 'stage642-restored-development-delta.json.gz.b64')
    parser.add_argument('--current', type=Path, default=HERE / 'stage642-postgate-delta.json.gz')
    args = parser.parse_args()
    if args.base:
        require(args.output is not None and args.handoff is not None, 'Specify output and handoff with base')
        apply(args.base.resolve(), args.output.resolve(), args.handoff, args.restored, args.current)
    else:
        packets(args.restored, args.current)
        print('Both pinned development packets reconcile without membership or owner conflicts.')


if __name__ == '__main__':
    main()

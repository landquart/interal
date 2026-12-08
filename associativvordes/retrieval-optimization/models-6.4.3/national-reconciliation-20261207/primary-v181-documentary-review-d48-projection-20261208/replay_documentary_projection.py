"""Rebuild the V181 exact documentary review projection, separately from membership and ranks.

Usage: python replay_documentary_projection.py queue.gz d1.gz d2.jsonl extension.jsonl output.sqlite
The queue and prior evidence are the inputs the D11 validator pins. The SQLite
contains proof and unresolved source identities only, never frequency values,
membership admissions, or validation identities.
"""
import argparse
import collections
import hashlib
import json
import pathlib
import sqlite3
import tempfile
import validator as d11

def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def dbsha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def run(queue, d1, d2, extension, output):
    if output.exists():
        raise FileExistsError(output)
    original = d11.load(queue)
    proofs = d11.load(d1) + [
        p for p in d11.load(d2) if p['research_status'] == 'documented_model_reference'
    ] + d11.load(extension)
    selected = {d11.indexkey(p): p for p in proofs}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp = pathlib.Path(tmp)
        d11.main(queue, d1, d2, extension, tmp / 'validated')
        receipt = json.loads((tmp / 'validated' / 'receipt.json').read_text())
        expected = receipt['cumulative_documentary_scopes']
        assert len(proofs) == len(selected) == expected
        target = tmp / 'projection.sqlite'
        db = sqlite3.connect(target)
        try:
            db.executescript('''PRAGMA page_size=4096;
                PRAGMA application_id=0x494e5452;
                PRAGMA user_version=1;
                CREATE TABLE exact_scope (
                    family TEXT NOT NULL, census_key TEXT NOT NULL, source_identity TEXT NOT NULL,
                    language TEXT NOT NULL CHECK(language IN ('en','de','ru')),
                    reference TEXT NOT NULL, disposition TEXT NOT NULL
                      CHECK(disposition IN ('documentary_model','different_etymon','open')),
                    model_reference TEXT, documentary_proof TEXT,
                    CHECK((disposition='documentary_model' AND model_reference IS NOT NULL AND documentary_proof IS NOT NULL)
                       OR (disposition='different_etymon' AND model_reference IS NULL AND documentary_proof IS NOT NULL)
                       OR (disposition='open' AND model_reference IS NULL AND documentary_proof IS NULL)),
                    PRIMARY KEY (family,census_key,source_identity)
                ) WITHOUT ROWID;
                CREATE INDEX exact_scope_by_language ON exact_scope(language,disposition);
                CREATE INDEX exact_scope_by_model ON exact_scope(model_reference);
                CREATE TABLE receipt(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
            ''')
            data = []
            for x in original:
                key = d11.indexkey(x)
                p = selected.get(key)
                disposition = ('different_etymon' if p.get('evidence_status') == 'documentary_distinct_etymon_only' else 'documentary_model') if p else 'open'
                m = (p.get('model_reference') or p.get('formation_model_reference') or p.get('model')) if p else None
                if p and not m and disposition == 'documentary_model':
                    raise ValueError(f'no documentary model reference for {x["reference"]}')
                data.append((key[0], key[1], encode(key[2]), x['language'], x['reference'], disposition, m, encode(p) if p else None))
            db.executemany('INSERT INTO exact_scope VALUES (?,?,?,?,?,?,?,?)', sorted(data))
            receipt.update(dict(
                projection_only=True, admissions=0, membership_changes=0, frequency_writes=0, rank_changes=0,
                projection_rows_by_language={k:{s:n for l,s,n in db.execute('SELECT language, disposition, count(*) FROM exact_scope GROUP BY language,disposition') if l==k} for k in sorted({x['language'] for x in original})},
                sqlite_version=sqlite3.sqlite_version))
            db.executemany('INSERT INTO receipt VALUES (?,?)', [(k,encode(v)) for k,v in sorted(receipt.items())])
            assert db.execute('SELECT count(*) FROM exact_scope').fetchone()[0] == len(original)
            assert db.execute('SELECT count(*) FROM exact_scope WHERE disposition != "open"').fetchone()[0] == expected
            assert db.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
            assert {l:n for l,n in db.execute('SELECT language,count(*) FROM exact_scope WHERE disposition="open" GROUP BY language')} == receipt['residual_by_language']
            db.commit()
        finally:
            db.close()
        result = receipt | dict(projection_sha256=dbsha(target))
        target.replace(output)
    print(encode(result))

if __name__ == '__main__':
    app = argparse.ArgumentParser(description=__doc__)
    for name in ('queue','d1','d2','extension','output'):
        app.add_argument(name, type=pathlib.Path)
    q = app.parse_args()
    run(q.queue,q.d1,q.d2,q.extension,q.output)

"""Validate and materialize an exact-scope experimental binding delta, without allocating canonical IDs."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import time

BASE_PIN = 'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
CATALOG_PIN = '328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef'

def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)

def verify_and_build(data, base, catalog, out):
    t0 = time.perf_counter()
    if (digest(base), digest(catalog)) != (BASE_PIN, CATALOG_PIN):
        raise ValueError('pinned source mismatch')
    records = data['records']
    heads = {h['source_ref']: h for h in data['heads']}
    if len(heads) != len(data['heads']):
        raise ValueError('duplicate head reference')
    scopes = set()
    with readonly(base) as b, readonly(catalog) as c:
        for r in records:
            k = (r['family'], r['language'], r['archive_sha256'], r['line'], r['slot'])
            if k in scopes: raise ValueError('duplicate exact scope')
            scopes.add(k)
            if r['head_ref'] is not None:
                h = heads[r['head_ref']]
                if (h['family'],h['language']) != (r['family'],r['language']):
                    raise ValueError('head crosses family or language')
            for w in set([r['word'],r.get('normalized_form',r['word'])]):
                if b.execute('SELECT 1 FROM owner_entry e JOIN owner_decision d ON d.entry_id=e.id WHERE e.language=? AND e.word=? AND d.family_id=? AND d.status=\'excluded\'',(r['language'],w,r['family'])).fetchone():
                    raise ValueError('prior owner exclusion')
                if c.execute('SELECT 1 FROM decision WHERE language=? AND lemma=? AND family=? AND eligibility=\'excluded\'',(r['language'],w,r['family'])).fetchone():
                    raise ValueError('prior catalog exclusion')
        for h in heads.values():
            if h['kind']=='existing_catalog_reading':
                x=c.execute('SELECT a.language,a.word,a.pos,a.raw_sha256,r.id,r.glosses FROM source_article a JOIN source_reading r ON (a.edition,a.line)=(r.edition,r.line) WHERE a.edition=? AND a.line=? AND r.slot=?',(h['edition'],h['line'],h['slot'])).fetchone()
                if not x or x[:5]!=(h['language'],h['lemma'],h['pos'],h['raw_sha256'],h['source_ref']): raise ValueError('catalog reading mismatch')
                if 'смешной' not in x[5]: raise ValueError('unexpected lexical reading')
            elif h['kind']=='existing_development_archive':
                x=b.execute("SELECT family,language,word,lexeme_id,sense_id,json_extract(payload,'$.status') FROM archival_diagnostic WHERE id=? AND split='development'",(h['source_ref'],)).fetchone()
                if x != (h['family'],h['language'],h['lemma'],h['lexeme_id'],h['sense_id'],'working_included'): raise ValueError('archive identity mismatch')
            elif h['kind']=='external_documentary_head':
                if not h['locator'] or not h['source_url'] or h['lexeme_id'] is not None: raise ValueError('external source head must not fabricate canonical ID')
            else: raise ValueError('unrecognized source head')
    if any(r['status']=='insufficient_evidence' and (r['head_ref'] is not None or r['eligible_raw_reading'] is not None) for r in records): raise ValueError('unresolved scope promoted')
    if any(r['status']=='editorial_correction_bound' and r['eligible_raw_reading'] is not None for r in records): raise ValueError('source anomaly promoted')
    if any(r['canonical_membership_created'] for r in records): raise ValueError('unexpected canonical grant')
    tmp=Path(str(out)+'.partial')
    tmp.unlink(missing_ok=True)
    with sqlite3.connect(tmp) as d:
        d.execute('PRAGMA foreign_keys=ON')
        d.executescript('''CREATE TABLE source_head(source_ref TEXT PRIMARY KEY, family TEXT NOT NULL, language TEXT NOT NULL, lemma TEXT NOT NULL, pos TEXT NOT NULL, payload TEXT NOT NULL);
CREATE TABLE source_binding(family TEXT NOT NULL,language TEXT NOT NULL,archive_sha256 TEXT NOT NULL,line INTEGER NOT NULL,slot INTEGER NOT NULL,word TEXT NOT NULL,raw_sha256 TEXT NOT NULL,status TEXT NOT NULL,head_ref TEXT REFERENCES source_head(source_ref),payload TEXT NOT NULL,PRIMARY KEY(family,language,archive_sha256,line,slot)) WITHOUT ROWID;''')
        d.executemany('INSERT INTO source_head VALUES(?,?,?,?,?,?)',[(h['source_ref'],h['family'],h['language'],h['lemma'],h['pos'],canonical(h)) for h in sorted(heads.values(),key=lambda x:x['source_ref'])])
        d.executemany('INSERT INTO source_binding VALUES(?,?,?,?,?,?,?,?,?,?)',[(r['family'],r['language'],r['archive_sha256'],r['line'],r['slot'],r['word'],r['raw_sha256'],r['status'],r['head_ref'],canonical(r)) for r in sorted(records,key=lambda x:(x['family'],x['language'],x['archive_sha256'],x['line'],x['slot']))])
        if d.execute('PRAGMA integrity_check').fetchone()!=('ok',) or d.execute('PRAGMA foreign_key_check').fetchone() is not None: raise ValueError('delta integrity failure')
        counts=dict(d.execute('SELECT status,COUNT(*) FROM source_binding GROUP BY status'))
        d.commit()
    tmp.replace(out)
    return {'scopes':len(scopes),'distinct_heads':len(heads),'status_counts':counts,'integrity_check':'ok','foreign_key_check':'ok','source_pins_verified':True,'existing_archive_heads_verified':sum(h['kind']=='existing_development_archive' for h in heads.values()),'existing_catalog_readings_verified':sum(h['kind']=='existing_catalog_reading' for h in heads.values()),'external_documentary_heads':sum(h['kind']=='external_documentary_head' for h in heads.values()),'canonical_memberships_created':0,'production_changed':False,'independent_test_used':False,'elapsed_seconds':round(time.perf_counter()-t0,3),'delta_sha256':digest(out)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('data','base','catalog','out'): p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(verify_and_build(json.loads(a.data.read_text()),a.base,a.catalog,a.out),ensure_ascii=False,sort_keys=True,indent=2))

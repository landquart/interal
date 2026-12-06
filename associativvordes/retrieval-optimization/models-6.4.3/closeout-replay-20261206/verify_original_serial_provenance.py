#!/usr/bin/env python3
"""Verify frozen replay-643 complete proofs against the published projection.

Read-only. Optional original checkpoint verifies the exact serialized event bodies,
and optional current checkpoint confirms all proof-bearing memberships are unchanged
in the current scope/model binding projection. No events/model rows are inserted.
"""
import argparse, base64, gzip, hashlib, json, sqlite3
from pathlib import Path

PROJECTION = 'c3d1f9a9c5c79b49244cfc37db2dbe66a0d73368'
# Universal, input repo commit's authoritative release receipt locks.
SUFFIX = '2cccdc949217e191ceddb5436c3f370a3596d1bdb5967f31a2ae668d5ca76390'
GRAPH = '62f7a6dbe9de09b10295bff4c98e184667637bec8a6d3f699c0c62ba8aad4adf'
ORIGINAL = '2a7f0d568a234b7088e7cbb91416d7bdbc6dd5f70a11c3669bcb7288633cc1e6'
TYPES = ('exact_fixed642_later_suffix_reuse', 'exact_same_family_serial_graph')
PROJECTION_KEYS = frozenset(('scope','word','lexeme','sense','family','language',
    'documented_model','documented_first_component','parent_membership_id',
    'parent_lexeme_id','parent_sense_id','later_suffix','id','authority'))

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def expected(cond, info): 
    if not cond: raise ValueError(info)
def read_proof(p, sha, n):
    expected(digest(p)==sha, 'Proof archive SHA: '+p.name)
    with gzip.open(p, 'rt', encoding='utf-8') as f: r=list(map(json.loads,f))
    expected(len(r)==n and len({x['scope'] for x in r})==n, 'Proof scope count: '+p.name)
    return r
def read_db(p): return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
def blob_digest(data): return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()

def verify(projection, suffix, graph, original=None, current=None):
    raw=gzip.decompress(base64.b64decode(b''.join(projection.read_bytes().split()),validate=True))
    expected(blob_digest(raw)==PROJECTION, 'Published projection Git blob SHA')
    proj={p['scope']:p for p in json.loads(raw)}
    expected(len(proj)==274 and all(p.keys()==PROJECTION_KEYS for p in proj.values()), 'Invalid projection shape or cardinality')
    rows1,rows2=read_proof(suffix,SUFFIX,248),read_proof(graph,GRAPH,26)
    rows=rows1+rows2
    expected({r['scope'] for r in rows}==proj.keys(), 'Projected and full proof scopes differ')
    for r in rows:
        i=r['scope']
        expected({k:r[k] for k in PROJECTION_KEYS}==proj[i], 'Projected and full identity differ '+i)
        expected(r['development_only'] and r['first_component_proven'] and not any(
            r.get(k) for k in ('frequency_transferred','membership_changed','protected','production')),
            'Invalid proof state '+i)
    expected(all(r['original_confirmed_membership']['id']==r['scope'] and
        r['exact_documentary_record']['id'] in r['evidence_ids'] and r['source_locus'] in r['source_loci']
        for r in rows1), 'Missing exact intake evidence')
    expected(all(r.get('proof_edges') and all(e['parent']==r['parent_membership_id'] and
        e['suffix']==r['later_suffix'] for e in r['proof_edges']) for r in rows2), 'Missing exact graph evidence')
    receipt=dict(scope_projection_git_blob_sha1=PROJECTION, suffix_events=len(rows1), graph_events=len(rows2),
        total_events=len(rows), suffix_sha256=SUFFIX, graph_sha256=GRAPH, source_index_unchanged=True,
        global_certificates_claimed=0)
    if original:
        expected(digest(original)==ORIGINAL, 'Original SQLite SHA')
        with read_db(original) as db:
            select='SELECT payload FROM evidence_event WHERE json_extract(payload,\'$.type\')=?'
            for kind, expected_records in zip(TYPES,(rows1,rows2)):
                got={x['record']['scope']:x['record'] for p, in db.execute(select,(kind,)) if (x:=json.loads(p))}
                expected(got=={x['scope']:x for x in expected_records}, 'Original SQL ledger mismatch '+kind)
        receipt['original_index_sha256']=ORIGINAL
    if current:
        with read_db(current) as db:
            select='SELECT m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,json_extract(m.payload,\'$.documented_first_component\') FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.id=?'
            cols=('lexeme','sense','family','language','documented_model','documented_first_component')
            for r in rows:
                expected(db.execute(select,(r['scope'],)).fetchone()==tuple(r[k] for k in cols), 'Current binding projection differs '+r['scope'])
        receipt['current_index_sha256']=digest(current)
    return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('projection','suffix','graph'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('original','current'):p.add_argument('--'+k,type=Path)
    print(json.dumps(verify(**vars(p.parse_args())),ensure_ascii=False,indent=2,sort_keys=True))

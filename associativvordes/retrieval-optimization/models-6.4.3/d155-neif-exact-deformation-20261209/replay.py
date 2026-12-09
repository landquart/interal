"""Apply one evidence-backed deformation disposition to the V181 research queue only."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

Q = 'b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015'
D = '69c5bceaf4c012da9342f333f8bd32cd5a55a0157e3ec9fbdb83fe27761a9792'
M = '2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
F = 'et11:family:nasc'
KEY = [
    F, '13288d17a64833edff9233ce565053b9a2ccb1da170b20682f5b47942762a3d9',
    ['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
     551377, 0, 'da8aa26bee05f4c91ac7074d828a9bfceb3f51936f9af48ae17a037c2363d367',
     'en-neif-en-noun-dKQN3Erf'],
]
NEIF = re.compile(rb'\b(?:551377|nei[fv]e?|nief)\b', re.I)

def digest(s):
    return hashlib.sha256(s).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def load_pinned(path, sha):
    raw = path.read_bytes()
    require(digest(raw) == sha, f'Unexpected input SHA-256: {path.name}')
    return raw

def owner_guard(raw):
    d = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
    require(not NEIF.search(d), 'Potential owner decision: manual scope comparison required')

def apply(queue, proof, methodology, db, owner_manifest, root, output):
    raw = load_pinned(queue, Q)
    load_pinned(methodology, M)
    evidence = json.loads(load_pinned(proof, D))
    gates = [g for g in evidence['gates'] if g['record'][0] == KEY]
    require(len(gates) == 1 and gates[0]['type'] == 'root_form_rejection_proposal', 'Missing exact proof')
    paths = json.loads(owner_manifest.read_bytes())
    require(len(paths) == 12, 'Incomplete checked owner decision set')
    for p, sha in sorted(paths.items()):
        owner_guard(load_pinned(root / p, sha))
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as con:
        con.execute('PRAGMA query_only=ON')
        tables = ['intake_identity', 'owner_model_resolution', 'residual']
        table_counts = {}
        for table in tables:
            n, = con.execute(f'SELECT count(*) FROM {table}').fetchone()
            for payload, in con.execute(f'SELECT payload FROM {table}'):
                owner_guard(payload.encode())
            table_counts[table] = n
        member, = con.execute('SELECT payload FROM membership WHERE id=? AND family=? AND language=?',
                              ('et11:membership:7899', F, 'en')).fetchone()
        model = 'stage643:model:nasc:en:latin-pivot:natiuus'
        model_rows = list(con.execute('SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',(F,'en')))
        require(len(model_rows)==6, 'Unexpected NASC model registry')
        for _id, payload in model_rows:
            owner_guard(json.dumps(json.loads(payload)['candidates']).encode())
        m = dict(model_rows)
        can = json.loads(m[model])['candidates']
        require(any(c['word']=='native' and 'et11:membership:7899' in c['scopes'] for c in can), 'Anchor mismatch')
        for payload, in con.execute('SELECT payload FROM membership WHERE family=? AND language=?',(F,'en')):
            owner_guard(payload.encode())
    validated=[]
    kept=[]
    for line in raw.splitlines(keepends=True):
        row=json.loads(line)
        if row['scope_key']==KEY:
            require(row['reference']=='neif\tnoun' and not row['counted_as_resolved']
                    and row['next_gate']=='verify_exact_root_form_rejection_proposal','Prior state changed')
            validated.append(row)
        else:
            kept.append(line)
    require(len(validated)==1 and len(kept)==45,'Wrong exact-scope effect')
    out=b''.join(kept)
    require(Counter(json.loads(line)['language'] for line in kept)=={'en':38,'de':7},'Unexpected queue counts')
    require(output.resolve() not in {p.resolve() for p in (queue, proof, methodology, db, owner_manifest)},
            'Output must not replace any input')
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(out)
    try:
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)
    return {
        'schema':'stage643-v181-documentary-exact-exclusion/1',
        'scope_key':KEY,
        'status':'documentary_nonadmissible_deformed_root',
        'application':'V181 research worklist overlay only',
        'reason':'The legal noun descends via Old French neif from Medieval Latin nativus. The final f continues suffix v, not the lost radical t; the confirmed English nat- control cannot be recovered from neif itself. Historical kinship is preserved as evidence, not transferred as a model binding.',
        'gloss':gates[0]['record'][1][0],
        'sources':gates[0]['sources']+['https://ocw.ui.ac.id/pluginfile.php/1102/mod_folder/content/0/Origins%20-%20An%20Etymological%20Dictionary%20of%20Modern%20English.pdf?forcedownload=1#page=2128'],
        'scope_reviewed_delta':1,
        'worklist_reviewed':506,
        'worklist_total':551,
        'documented_existing_model_unchanged':477,
        'worklist_remaining_by_language':{'en':38,'de':7,'ru':0},
        'canonical_database_mutations':0,
        'binding_mutations':0,
        'frequency_mutations':0,
        'rank_mutations':0,
        'coarse_frontier_policy':'Do not remove the whole neif/nief head from the archived frontier: its aggregate outside-open entry lacks an exact sense ID.',
        'checked_archived_owner_and_intake_row_counts':table_counts,
        'checked_repository_owner_files':len(paths),
        'pin_verified_queue':Q,
        'pin_methodology':M,
        'pin_d128_evidence':D,
        'pin_remaining_queue':digest(out),
        'pin_positive_control_membership':digest(member.encode()),
        'pin_positive_control_model':digest(m[model].encode()),
    }

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['queue','proof','methodology','db','owner_manifest','root','output']:
        p.add_argument(name,type=Path)
    print(json.dumps(apply(**vars(p.parse_args())),ensure_ascii=False,sort_keys=True,indent=2))

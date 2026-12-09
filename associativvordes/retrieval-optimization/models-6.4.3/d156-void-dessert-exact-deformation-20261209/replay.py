"""Reproduce the exact dessert-noun rejection in the V181 research worklist."""
import gzip
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def read(path, pin):
    raw = path.read_bytes()
    require(sha(raw) == pin, 'Input mismatch: ' + path.name)
    return raw

TOKEN = re.compile(rb'\b(?:void|voidee?|voydee?)\b|en-void-en-noun-lKL-aWux|(?<!\d)11264(?!\d)', re.I)
NEY = ('et11:family:nasc', 551377, 0)
VAC = ('et11:family:vac', 11264, 0)

def key(row):
    k = row['scope_key']
    return k[0], k[2][1], k[2][2]

def guarded(raw):
    if raw.startswith(b'\x1f\x8b'):
        raw = gzip.decompress(raw)
    require(not TOKEN.search(raw), 'Potential owner decision: check exact scope before applying')

def run(q, proof, method, db, owners, root, output):
    before155 = read(q, 'b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015')
    prior = b''.join(l for l in before155.splitlines(keepends=True) if key(json.loads(l)) != NEY)
    require(sha(prior) == '00178f27d197ac0ed3e89985d113503cdadf7be0969d46210d337e9fee7975b0', 'D155 queue differs')
    p = json.loads(read(proof,'4a0adc46778832ebc634fefb08ea1a1a20d7141a24014fc0d219bb6a8f19b146'))
    read(method, '2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c')
    pins = json.loads(owners.read_bytes())
    require(len(pins)==17, 'Incomplete checked owner evidence')
    for f, h in sorted(pins.items()):
        guarded(read(root/f,h))
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as con:
        con.execute('PRAGMA query_only=ON')
        protection = {}
        for table in ('intake_identity','owner_model_resolution','residual'):
            protection[table] = 0
            for (record,) in con.execute('SELECT payload FROM '+table):
                guarded(record.encode())
                protection[table] += 1
        members = list(con.execute('SELECT id,payload FROM membership WHERE family=? AND language=?', (VAC[0],'en')))
        for _id, payload in members:
            guarded(payload.encode())
        require('et11:membership:12298' in dict(members), 'VAC control missing')
        m = list(con.execute('SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',(VAC[0],'en')))
        require(len(m)==4, 'VAC archive registry changed')
        for _id, payload in m:
            guarded(json.dumps(json.loads(payload)['candidates']).encode())
    hit, kept = [], []
    for line in prior.splitlines(keepends=True):
        row=json.loads(line)
        if key(row)!=VAC: kept.append(line); continue
        require(row['scope_key']==p['archive_scope'] and row['reference']=='void\tnoun' and
                row['next_gate']=='verify_exact_root_form_rejection_proposal' and
                not row['counted_as_resolved'], 'Target identity or disposition mismatch')
        hit.append(row)
    require(len(hit)==1 and Counter(json.loads(l)['language'] for l in kept)=={'en':37,'de':7},'Wrong worklist effect')
    out = b''.join(kept)
    require(output.resolve() not in {x.resolve() for x in (q,proof,method,db,owners)},'Output must be independent')
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as t:
        temp=Path(t.name)
        t.write(out)
    try: temp.replace(output)
    finally: temp.unlink(missing_ok=True)
    return {'scope_key':p['archive_scope'],'gloss':'A voidee.',
            'status':'documentary_nonadmissible_deformed_root','application':'V181 research worklist only',
            'reason':'The dessert noun is historically from voidee, through the voider branch. The VAC dorsal no longer has a distinguishable consonantal reflex. The vowel may preserve a historical trace; final d instead belongs to the formative t. Historical relationship alone does not establish an undeformed root.',
            'sources':p['citations']|{'tlf_verb_exact_etymology':'https://www.cnrtl.fr/etymologie/vider','tlf_latin_family':'https://www.cnrtl.fr/etymologie/vide','logie_1892_printed_47_comparative_development':'https://etudespicardes.eu/wp-content/uploads/2026/01/logie_1892_Phonology_of_the_Patois_of_Cachy_Somme-1.pdf#page=55'},
            'worklist_reviewed':507,'worklist_total':551,'worklist_remaining_by_language':{'en':37,'de':7,'ru':0},
            'documented_existing_model_unchanged':477,'other_etymon_unchanged':28,'exact_deformation_dispositions':2,
            'canonical_database_mutations':0,'binding_mutations':0,'frequency_mutations':0,'rank_mutations':0,
            'coarse_frontier_policy':'Preserve unscoped homographs and archive headword competitors; this is only dessert scope [11264,0].',
            'checked_owner_files':len(pins),'owner_pins_sha256':sha(owners.read_bytes()),'checked_archive_tables':protection,
            'checked_vac_candidates':len(m),'checked_vac_members':len(members),
            'd155_queue_sha256':sha(prior),'remaining_queue_sha256':sha(out)}

if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),ensure_ascii=False,sort_keys=True,indent=2))

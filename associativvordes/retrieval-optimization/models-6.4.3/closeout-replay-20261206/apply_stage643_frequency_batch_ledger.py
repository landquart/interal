"""Replay a manifest of independently reviewed frequency packets, never applying new membership."""
from __future__ import annotations
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from automatic_frequency import canon, digest

COMMANDS = {
    'stage643_fr_lexical_ipm.py': ('apply',), 'apply_es_corpus_ipm.py': (),
    'apply_replay175_contextual_floors.py': (), 'apply_replay182_contextual_floors.py': (),
    'apply_replay183_contextual_floors.py': (), 'apply_replay189_contextual_floors.py': (),
    'apply_bnc_round_before_lookup_five.py': (), 'apply_bnc_exact_sole_literal_two.py': (),
    'apply_sharoff_ru_ipm.py': (), 'apply_replay191_contextual_floors.py': (), 'apply_replay195_contextual_floors.py': (), 'apply_verified_fr_pos_subtotals.py': (),
}
HEX=re.compile(r'[a-f0-9]{64}')
NAME=re.compile(r'[0-9a-z_-]+(?:\.[0-9a-z_-]+)*')
SNAPSHOT=re.compile(r'(?:with-[a-z0-9-]+|index)\.sqlite')
IMMUTABLE_COUNTERS=('membership_changes','model_binding_changes','protected_changes')

def inputs(pack: Path, manifest: Path):
    d=json.loads(manifest.read_text())
    if set(d)!= {'schema','starting_snapshot','batches'} or d['schema']!='stage643-frequency-batch-ledger/1':
        raise ValueError('unsupported manifest schema')
    if not SNAPSHOT.fullmatch(d['starting_snapshot']) or not d['batches']:
        raise ValueError('invalid ledger mode')
    seen=set(); prior=d['starting_snapshot']; files={manifest}
    for b in d['batches']:
        if set(b) != {'applier','kind','delta','delta_sha256','output'} or b['applier'] not in COMMANDS:
            raise ValueError('unregistered frequency proof applier')
        if not (NAME.fullmatch(b['delta']) and b['delta'].endswith('.gz') and
                HEX.fullmatch(b['delta_sha256']) and SNAPSHOT.fullmatch(b['output']) and
                b['output'] not in seen and b['output']!=d['starting_snapshot'] and prior!='index.sqlite'):
            raise ValueError('invalid proof or repeated output')
        files.add(pack/b['applier']); seen.add(b['output']);prior=b['output']
        if b['kind']=='single':
            chunks=(pack/b['delta'],)
        elif b['kind']=='split':
            chunks=tuple(sorted(pack.glob(b['delta']+'.part-*')))
            if not chunks or [p.name.rsplit('-',1)[-1] for p in chunks]!=[str(i).zfill(2) for i in range(len(chunks))]:
                raise ValueError('missing or unordered source shards')
        else:
            raise ValueError('invalid source storage')
        if not all(p.is_file() for p in chunks):
            raise FileNotFoundError(b['delta'])
        files.update(chunks)
        b['chunks']=chunks
    if prior!='index.sqlite' or not all(p.is_file() for p in files):
        raise ValueError('ledger is not a full allowlisted snapshot chain')
    return d, files

def require_zero_changes(receipt):
    counters=receipt.get('counts',{})
    if not isinstance(counters,dict):
        raise ValueError('invalid frequency mutation counters')
    for k in IMMUTABLE_COUNTERS:
        values=[x[k] for x in (receipt,counters) if k in x]
        if not values or any(type(x) is not int or x!=0 for x in values):
            raise ValueError('nonzero or missing immutable frequency counter '+k)

def apply(pack: Path, manifest: Path, stamp: Path, books: Path, wiki: Path):
    plan,_=inputs(pack,manifest)
    current=stamp/plan['starting_snapshot']; before=digest(current); start=before
    steps=[]
    for b in plan['batches']:
        target=stamp/b['output']
        if target.exists() or target.with_suffix('.json').exists():
            raise FileExistsError(target)
        work=target.parent
        with tempfile.TemporaryDirectory(prefix='.linked-frequency-input-',dir=work) as td:
            if b['kind']=='single':
                delta=b['chunks'][0]
            else:
                delta=Path(td)/b['delta']
                with delta.open('wb') as out:
                    for part in b['chunks']:
                        with part.open('rb') as src:shutil.copyfileobj(src,out)
            if digest(delta)!=b['delta_sha256']:
                raise ValueError('unapproved packet bytes '+b['delta'])
            tail=['--index',str(current),'--delta-sha',b['delta_sha256'],'--out',str(target)]
            if b['applier']=='apply_verified_fr_pos_subtotals.py':
                # The adapter verifies the hashes and literal POS lines of these two
                # already approved original sources, which are also locked by the outer replay.
                tail+=['--packet',str(delta),'--books',str(books),'--wiki',str(wiki)]
            else:tail+=['--delta',str(delta)]
            subprocess.run([sys.executable,str(pack/b['applier']),*COMMANDS[b['applier']],*tail],check=True)
        receipt=json.loads(target.with_suffix('.json').read_text())
        previous=receipt.get('input_index_sha256',receipt.get('input_sha256'))
        after=receipt['output_sha256']
        require_zero_changes(receipt)
        if (previous!=before or not isinstance(after,str) or not HEX.fullmatch(after)
            or receipt['delta_sha256']!=b['delta_sha256'] or target.stat().st_size==0 or digest(target)!=after):
            raise ValueError('frequency proof chain drift at '+b['output'])
        steps.append({'packet':b['delta'],'proof_sha256':b['delta_sha256'],'applier':b['applier'],
                      'input_index_sha256':previous,'output_index_sha256':after,'receipt_sha256':digest(target.with_suffix('.json'))})
        # All intermediates are private to the outer disposable transaction. Its
        # published checkpoint and original input remain untouched until dual verification.
        current.unlink()
        current,before=target,after
    if digest(current)!=before:raise ValueError('final frequency chain index mismatch')
    rec={'schema':'stage643-applied-frequency-batch-ledger/1','starting_sqlite_sha256':start,'final_sqlite_sha256':before,
         'manifest_sha256':digest(manifest),'steps':steps,'count':len(steps),'membership_changes':0,'model_binding_changes':0,'protected_changes':0}
    out=stamp/'frequency-batch-ledger.json'
    with tempfile.NamedTemporaryFile(mode='w',prefix='.ledger-',dir=stamp,delete=False) as t:
        t.write(canon(rec)+'\n');p=Path(t.name)
    p.replace(out)
    print(canon({'verified_frequency_batch_ledger':len(steps),'final_sqlite_sha256':before}))

if __name__=='__main__':
    pack,manifest,stamp,books,wiki=map(lambda s:Path(s).resolve(),sys.argv[1:])
    apply(pack,manifest,stamp,books,wiki)

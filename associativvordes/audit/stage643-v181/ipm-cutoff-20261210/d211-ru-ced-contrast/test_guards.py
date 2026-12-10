#!/usr/bin/env python3
"""Verify no inferred transfer from archive gaps, homographs, or ancestor."""
import copy,json,sys
from pathlib import Path
import compile as c
b=c.b
with b.ro(sys.argv[1]) as db:
    cfg=json.loads(Path(__file__).with_name('locks.json').read_text()); raw=cfg['raw']
    assert len(c.compile(db,cfg,raw)['models'])==4
    for modify in (
        lambda x:x[1]['heads'][0]['senses'].pop(),
        lambda x:x[1]['heads'][1]['etymology_texts'].__setitem__(0,'из lat. processio'),
        lambda x:x[0]['heads'].append(dict(x[0]['heads'][0])),
    ):
        changed=copy.deepcopy(raw);modify(changed)
        try:c.compile(db,cfg,changed)
        except ValueError:pass
        else:raise AssertionError('unsafe morph census accepted')
    changed=copy.deepcopy(cfg);changed['plan']['archive_sha256'][b.T[0]][b.A[0]]='0'*64
    try:c.compile(db,changed,raw)
    except ValueError:pass
    else:raise AssertionError('unlocked archive accepted')
print('4 negative guard cases passed; positive proof checked')

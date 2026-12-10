#!/usr/bin/env python3
"""Read-only negative controls over exact archive, owner, held and rank gates."""
from copy import deepcopy
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
r=spec_from_file_location('d204',here/'compile.py');m=module_from_spec(r);r.loader.exec_module(m)
p=json.loads((here/'scope-locks.json').read_text())
with m.ro(sys.argv[1]) as c:
    out=m.compile(c,p);assert len(out['models'])==24 and not out['skipped']
    a=deepcopy(p);a[0]['archive_sha256'][m.T[0]][m.A[0]]='tamper'
    bad=m.compile(c,a);assert len(bad['models'])==20 and set(bad['skipped'].values())=={'archive_payload_drift'}
    a=deepcopy(p);a[-1]['supersessions'][0]['scope_sha256']='tamper'
    bad=m.compile(c,a);assert len(bad['models'])==22 and set(bad['skipped'].values())=={'supersession_identity_pin'}
    target=next(iter(p[2]['children']))
    real=m.q
    def held(conn,sql,args=()):
        if 'FROM residual WHERE instr(payload' in sql and args==('"'+target+'"',):return [(1,)]
        return real(conn,sql,args)
    m.q=held
    bad=m.compile(c,p);assert len(bad['models'])==22 and bad['skipped'][target]=='live_held_or_potential_scope:residual'
    def rival(conn,sql,args=()):
        x=real(conn,sql,args)
        if sql.startswith('SELECT payload FROM '+m.POOL) and args==(m.T[1],target):
            j=json.loads(x[0][0]);j['recorded_competitors']=[['external','new exact competitor',100,100]]
            return [(json.dumps(j),)]
        return x
    m.q=rival
    bad=m.compile(c,p);assert len(bad['models'])==22 and bad['skipped'][target]=='current_rank_or_pool_not_eligible'
    m.q=real
print('24 rows stable; changed empty archive, altered supersession, held scope and second-projection competitor all rejected')

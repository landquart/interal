#!/usr/bin/env python3
"""Read-only negative controls over exact-model eligibility."""
from copy import deepcopy
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys
D=Path(__file__).parent
s=spec_from_file_location('d207',D/'compile.py');m=module_from_spec(s);s.loader.exec_module(m)
C=json.loads((D/'proof.json').read_text())['recorded_native_bare_head_census']
def reject(f,txt):
 try:f()
 except ValueError as e:assert txt in str(e),e
 else:raise AssertionError(txt)
with m.db(sys.argv[1]) as c:
 assert len(m.compile(c,C)['models'])==4
 a=deepcopy(C);a[1]['documented_readings'].pop()
 reject(lambda:m.compile(c,a),'sense inventory changed')
 a=deepcopy(C);a[0]['etymology']='from compositio'
 reject(lambda:m.compile(c,a),'shared etymology')
 original=m.q
 def extra_model(c,sql,args=()):
  x=original(c,sql,args)
  return x+[(m.P+'other',)] if 'SELECT id FROM model WHERE family=' in sql else x
 m.q=extra_model
 reject(lambda:m.compile(c,C),'model registry drift')
 m.q=original
 def held(c,sql,args=()):
  return [(1,)] if 'FROM residual WHERE instr' in sql else original(c,sql,args)
 m.q=held
 reject(lambda:m.compile(c,C),'live_held_or_potential_scope')
 m.q=original
print('four exact rank rows, withheld reading, broad branch swap, changed registry, and held case tested')

"""Reject generic zero, accidental omission of a positive head and wrong source normalization."""
import copy,json,sys
from pathlib import Path
from replay import compile,ro,source
db,scan,app=map(Path,sys.argv[1:])
src=source(scan,app)
with ro(db) as c:
 assert len(compile(c,src)['envelopes'])==4
 for word,key,new in [('abstinent','has_positive_exact_head',False),('contactless','combined_guard_max_IPM',0.0),('simulated','combined_guard_max_IPM',300.0)]:
  q=copy.deepcopy(src);q['results'][word][key]=new
  try:compile(c,q)
  except ValueError:pass
  else:raise AssertionError(word)
 for w in ('ferruginously','risibility','veracious'):
  assert not src['results'][w]['has_positive_exact_head'] and not src['results'][w]['combined_guard_max_IPM']
 print('Verified four exact upper envelopes and kept three zero-census unknowns.')

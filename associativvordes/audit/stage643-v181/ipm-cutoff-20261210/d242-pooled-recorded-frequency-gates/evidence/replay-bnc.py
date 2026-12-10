"""One exact BNC doc ledger pass, using only conservative token or document-bin envelopes."""
import collections,gzip,hashlib,json,lzma,re,sys
from pathlib import Path
src,lookup=map(Path,sys.argv[1:])
def dh(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert dh(src)=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert dh(lookup)=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
look=json.load(gzip.open(lookup,'rt'))
def n(w):return ''.join(ch for ch in w.casefold() if ch.isalpha())
cr=collections.Counter();ca=collections.Counter();seq=collections.Counter();rare=collections.defaultdict(collections.Counter)
seen=set();last='';k=set()
# BNC ledger column 3 is document length, not identity. Count min on bins only;
# merging same-length documents increases the bound and cannot undercount.
with lzma.open(src,'rt') as f:
 for j,l in enumerate(f,1):
  w,v,lg=l.split();v=int(v);lg=int(lg)
  if w!=last:
   k=set();f0=n(w);a=n(look.get(w,w))
   if ({f0,a}&{'travel','travels','travelling','traveling','travelled','traveled'}):k.add('travel')
   if ({f0,a}&{'agency','agencies','agencys'}):k.add('agency')
   if any(x.startswith('travelagenc') for x in (f0,a)):k.add('phrase_joined')
   if any('resembl' in x for x in (f0,a)) and any('resembler' in x for x in (f0,a)):k.add('resembler')
   if any('nonvocational' in x for x in (f0,a)):k.add('nonvocational')
   last=w
  if 'travel' in k:cr[lg]+=v
  if 'agency' in k:ca[lg]+=v
  if 'phrase_joined' in k:seq[w]+=v
  for x in k & {'resembler','nonvocational'}:rare[x][w]+=v
assert j==13183627
pool=[[k,cr[k],ca[k],min(cr[k],ca[k])] for k in sorted(cr.keys()&ca.keys())]
print(json.dumps(dict(doclength_ledger_scope='grouped upper overlap, not observed phrase tokens',left_spelling_total=sum(cr.values()),right_spelling_total=sum(ca.values()),
 doclength_intersections=pool,travel_agency_joined=seq,phrase_max_original=sum(v[3] for v in pool)+sum(seq.values()),
 native_rare_matches=rare,source_sha256=dh(src),lookup_sha256=dh(lookup),n=j),sort_keys=True,ensure_ascii=False,indent=2))

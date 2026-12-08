"""Carry exact archived hold locators forward without counting them as resolutions."""
import collections,gzip,hashlib,json,pathlib,sys
import validator as v
queue, d1, d2, extension, old, target, receipt, *additional = sys.argv[1:]
original={v.indexkey(x):x for x in v.load(queue)}
assert len(original)==551
known=v.load(d1)+[x for x in v.load(d2) if x['research_status']=='documented_model_reference']+v.load(extension)
keys=[v.indexkey(x) for x in known]
assert len(keys)==len(set(keys)) and set(keys)<=set(original)
remain={k:x for k,x in original.items() if k not in set(keys)}
pointers={}
for x in v.load(old):
 k=v.indexkey(x)
 assert k in original and k not in pointers
 assert x['reference']==original[k]['reference'] and x['language']==original[k]['language']
 pointers[k]=x['previous_reviews'][:]
for fn in additional:
 n=pathlib.Path(fn).name
 for i,x in enumerate(v.load(fn),1):
  k=v.indexkey(x)
  assert k in original
  assert x['reference']==original[k]['reference'] and x['language']==original[k]['language']
  if k in remain:
   pointers.setdefault(k,[]).append(dict(ledger=n,line=i,matched_on='full_exact_key',status=x['status']))
data=b''
covered=0
for k in sorted(remain):
 x=remain[k]; p=pointers.get(k,[])
 covered+=bool(p)
 y=dict(family=x['family'],census_key=x['census_key'],source=x['slot']['source'],language=x['language'],reference=x['reference'],previous_reviews=p)
 data+=(json.dumps(y,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
packed=gzip.compress(data,mtime=0)
pathlib.Path(target).write_bytes(packed)
r=dict(total=len(remain),with_exact_prior_review=covered,not_in_indexed_ledgers=len(remain)-covered,by_language=dict(collections.Counter(x['language'] for x in remain.values())),canonical_changes=False,raw_sha256=v.sha(data),gzip_sha256=v.sha(packed))
pathlib.Path(receipt).write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
print(r)

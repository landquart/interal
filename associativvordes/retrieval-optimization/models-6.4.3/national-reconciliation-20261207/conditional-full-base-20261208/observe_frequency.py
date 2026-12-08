"""Look up all residual English spellings in the unchanged checksum-pinned source lists.

The lists are not sense-frequency corpora. Missing here is not absence in the
underlying corpus, and the published source contract determines any usable cap.
This script writes a read-only evidence receipt and does not change SQLite.
"""
import argparse,collections,gzip,hashlib,json,math,sqlite3,unicodedata
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('database','queue','sources','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def nfc(x):return unicodedata.normalize('NFC',x)
def folded(w):return nfc(w).casefold()
with gzip.open(a.queue,'rt')as f:rows=list(map(json.loads,f))
targets={nfc(r['reference'].split('\t')[0]) for r in rows}
assert all(r['language']=='en' for r in rows)
fmap=collections.defaultdict(list)
for x in targets:fmap[folded(x)].append(x)
sources={}
with sqlite3.connect(a.database.resolve().as_uri()+'?immutable=1',uri=True)as c:
 for source,k,hash0,available,payload in c.execute("select id,category,sha256,available,payload from ipm_source where language='en'"):
  lock=json.loads(payload)['lock'];assert available and lock['sha256']==hash0 and lock['category']==k
  b=(a.sources/Path(source).name).read_bytes();assert len(b)==lock['bytes'] and hashlib.sha256(b).hexdigest()==hash0
  def unique(pairs):
   r=dict(pairs)
   assert len(r)==len(pairs),'duplicate in source'
   return r
  items=json.loads(b,object_pairs_hook=unique)
  assert len(items)==lock['records']
  hits=collections.defaultdict(list)
  for rank,rec in items.items():
   assert rank.isdigit() and isinstance(rec,dict) and len(rec)==1
   (w,v),=rec.items();assert isinstance(w,str)and type(v)in(int,float)and math.isfinite(v)and v>=0
   for wanted in fmap.get(folded(w),[]):
    hits[wanted].append({'rank':int(rank),'source_spelling':w,'IPM':v,'kind':'exact' if nfc(w)==wanted else 'case_variant'})
  out={}
  for wanted in sorted(targets):
   hh=sorted(hits.get(wanted,[]),key=lambda q:q['rank']);vv=[x['IPM'] for x in hh if x['kind']=='exact']
   upper=sum(vv) if vv else 0 if lock['coverage']=='full' else lock.get('cutoffIpm') if lock['coverage']=='truncated' else None
   out[wanted]=dict(hits=hh,upper_IPM_for_exact_spelling=upper,typed_IPM_proven=False)
  sources[source]=dict(category=k,sha256=hash0,records=len(items),coverage=lock['coverage'],cutoff_IPM=lock.get('cutoffIpm'),results=out)
assert len(sources)==4
body={'conditional_only':True,'typed_scope_count':len(rows),'unique_spellings':len(targets),'source_pins_verified':True,'new_frequency_writes':0,'note':'No global frequency, representative or admission conclusion. Exact spelling aggregates are not sense-level data. Case rows are retained separately.','sources':sources}
a.output.write_bytes(gzip.compress((json.dumps(body,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode(),9,mtime=0))
print(json.dumps({'scopes':len(rows),'words':len(targets),'sources':{s:sum(any(y['kind']=='exact'for y in q['hits'])for q in o['results'].values())for s,o in sources.items()}},sort_keys=True))

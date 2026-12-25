"""python query_v5.py d424-index.sqlite /checkout/associativvordes/family-index-v5 en 00 123
Checks actual live Git blob before using zero-based membership ordinal; needs only one production shard.
"""
import sqlite3,sys,pathlib,gzip,json,hashlib,struct
from itertools import chain
database,root,lang,bucket,raw_offset=sys.argv[1:];i=int(raw_offset);assert lang in 'en de fr es it ru'.split() and len(bucket)==2 and all(t in '0123456789abcdef' for t in bucket)
p='members/'+lang+'/'+bucket+'.json.gz';db=sqlite3.connect(pathlib.Path(database).resolve().as_uri()+'?mode=ro',uri=True)
N,blob,order,labels,overlay=db.execute('select N,live_blob,route_order_sha256,classbits,overlay from v5_evidence_shard where path=?',(p,)).fetchone();assert 0<=i<N
b=(pathlib.Path(root)/p).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==blob,'wrong production shard'
h=hashlib.sha256();out=None;count=0
for f,rs in json.loads(gzip.decompress(b)).items():
 for row in rs:
  h.update((f+'\t'+row['lemma_id']+'\n').encode())
  if count==i:out=(f,row['lemma_id'],row['word'])
  count+=1
assert count==N and h.hexdigest()==order;code=(labels[i//4]>>(2*(i%4)))&3;flags=dict(struct.iter_unpack('<IB',overlay)).get(i,0)
print(json.dumps(dict(family=out[0],lemma_id=out[1],word=out[2],witness=['component_only','family_relation_not_naming_this_word','named_word_relation','manual_component_override'][code],weak_inflection=bool(flags&1),matching_directed_dictionary_edge=bool(flags&2)),ensure_ascii=False))

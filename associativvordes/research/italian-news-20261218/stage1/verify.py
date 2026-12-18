"""Recount independently, verify one-to-one provenance and full ledger."""
import collections,sys,orjson as js,re,unicodedata as ud,hashlib
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
report=js.loads((dst/'report.json').read_bytes())
word=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*")
artifact=re.compile(r'https?://|www\.|#gallery-\d+|windowWidth|datawrapper-height|\.single-post-new|\.getElementById\(|googletag\.|facebook-jssdk|TradingView\.widget|<script|CONDIVISIONI commenta|\ufffd|\u00ad|\u200b|\ufeff|[\x00-\x09\x0b-\x1f]',re.I)
ids={}; audit={};invalid=[]; c=collections.Counter(); seen=set()
for line in open(dst/'audit.jsonl','rb'):
 a=js.loads(line);i=a['id'];assert i not in audit
 audit[i]=(a['before'],a['after'])
for line in open(src/'corpus.jsonl','rb'):
 r=js.loads(line);i=r['id'];assert i not in ids
 n=r['words']
 if i in audit:
  before,n=audit.pop(i);assert before==r['words']
 ids[i]=n
assert len(ids)==1117958 and not audit
review={js.loads(x)[0] for x in open(dst/'review.jsonl','rb')}
with open(dst/'clean.txt','rb') as txt:
 for line in open(dst/'corpus.jsonl','rb'):
  r=js.loads(line);i=r['id'];s=r['text'];n=r['words']
  assert ids.pop(i)==n>0 and len(word.findall(s))==n,i
  assert ud.is_normalized('NFC',s),i
  review.discard(i)
  for part in s.split('\n'):
   assert txt.readline()==part.encode()+b'\n'
   h=hashlib.sha256(part.encode()).digest()
   assert h not in seen,i
   seen.add(h)
  m=artifact.search(s) if any(x in s for x in ("http","www.","#gallery","windowWidth","datawrapper","single-post","getElementById","googletag","facebook-jssdk","TradingView","<","CONDIVISIONI","�","\u00ad","\u200b","\ufeff")) else None
  if m:invalid.append([i,m[0]])
  c[i[0]]+=n
 assert not txt.read(1)
assert not review and all(v==0 for v in ids.values())
assert len(ids)==sum(s['discarded'] for s in report['sources'].values())
assert c=={k:v['word_output'] for k,v in report['sources'].items()}
print('markers',len(invalid),invalid[:10])
print('rows',1117958-len(ids),'blocks',len(seen),'words',sum(c.values()),c)
assert not invalid

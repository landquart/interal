"""Cross-check language review, traceability and residual URLs in final text."""
import csv,orjson as js,sys,re
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
csv.field_size_limit(10000000)
markers=re.compile(rb'https?://|www\.|#gallery-\d+|windowWidth|datawrapper-height|\.single-post-new|getElementById\(|googletag\.|facebook-jssdk|TradingView\.widget|<script|CONDIVISIONI commenta|clicca qui|abbonati al post per commentare',re.I)
with (dst/'review.tsv').open(encoding='utf8') as f:
 reviewed={(x['id'],int(x['segment']),x['top_language'],float(x['score'])) for x in csv.DictReader(f,delimiter='\t')}
with (dst/'review.jsonl').open('rb') as f:
 assert reviewed=={(i,*row) for i,marks in map(js.loads,f) for row in marks}
with (src/'corpus.jsonl').open('rb') as raw,(dst/'corpus.jsonl').open('rb') as clean:
 it=map(js.loads,clean)
 current=next(it)
 for line in raw:
  if current is None:break
  r=js.loads(line)
  if current['id']==r['id']:
   for field in ('date','url'):
    assert r.get(field)==current.get(field)
   current=next(it,None)
 assert current is None
dirty=[]
with (dst/'clean.txt').open('rb') as rows:
 for i,row in enumerate(rows):
  m=markers.search(row)
  if m:dirty.append((i,m[0]))
print('Review items',len(reviewed),'residual markers',len(dirty),dirty[:10])
assert not dirty

#!/usr/bin/env python3
"""Independent end-to-end recount and integrity validation of generated artifacts."""
from pathlib import Path
import zstandard as Z, collections, hashlib, json, re, sys
p=Path(__file__).resolve().parent
W = re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
fields=set('id text source genre url date country license words sha256'.split())
def audit(files):
 h=set(); ids=set(); dupl=collections.Counter(); summary={}
 for ff in files:
  ff=Path(ff); w=n=0; dds=set(); roots=set(); sub=[]
  with Z.open(ff,'rt') as f:
   for l in f:
    d=json.loads(l); assert fields<=d.keys()
    raw=d['text']; identifier=d['id']; hh=d['sha256']
    assert identifier not in ids,identifier
    assert raw and hh==hashlib.sha256(raw.encode()).hexdigest(),identifier
    wc=sum(1 for _ in W.finditer(raw)); assert wc==d['words'],identifier
    if d['genre']=='forum':
     assert d['author'] and d['url'] and d['license'] in {'CC BY-SA 2.5','CC BY-SA 3.0','CC BY-SA 4.0'},identifier
     if d['thread_id']==identifier:roots.add(identifier)
     else:sub.append(d['thread_id'])
    if d['genre']=='fiction':assert 'public domain in the usa' in d['rights_statement'].casefold(),identifier
    assert hh not in dds,identifier
    if hh in h:dupl[d['genre']]+=1
    h.add(hh);ids.add(identifier);dds.add(hh);w+=wc;n+=1
  assert set(sub)<=roots,(ff,len(set(sub)-roots))
  stat=ff.with_suffix('').with_suffix('.json')
  if stat.exists():
   source=json.loads(stat.read_text())
   with ff.open('rb') as f:assert source['artifact_sha256']==hashlib.file_digest(f,'sha256').hexdigest()
   assert (w,n)==(source['words'],source['docs'])
  summary[ff.name]={'words':w,'docs':n}
 return {'files':summary,'cross_source_exact_duplicate_records':dupl}
if __name__=='__main__':print(json.dumps(audit(sys.argv[1:]),indent=2,ensure_ascii=False))

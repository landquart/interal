import gzip,hashlib,itertools,json,sys
from pathlib import Path
edition='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
D=json.load(open('decisions.json')); selector={}; rows={}
with gzip.open('../batch7/final-remaining.jsonl.gz','rt')as f:
 for x in map(json.loads,f):
  ref=x['reference']
  if ref in D:
   assert ref not in rows and x['source'][0]==edition
   rows[ref]=x
assert set(rows)==set(D)
for ref, v in rows.items():
 x=v['source']
 selector[x[1]]=(ref.split('\t')[0],x[3],x[2],x[4],v['slot']['glosses'])
parent={3317:('currency','d954fa7c40bb2687ed1d758a80d50aee8569e511cb849eaaca9678dd0bc4cda3'),76669:('sensor','2bb38647b838d84e24a9f798d5bfa47890f102207187a32b3dda6ca25ee0b41e')}
for n,r in parent.items():selector[n]=r+(None,None,None)
p=Path(sys.argv[1])
with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==edition
ev={}
with gzip.open(p,'rb')as f:
 for i,s in enumerate(itertools.islice(f,max(selector)),1):
  if i not in selector:continue
  name,h,j,tid,gloss=selector[i];s=s.rstrip(b'\r\n')
  a=json.loads(s)
  assert hashlib.sha256(s).hexdigest()==h and a['word']==name and a['pos']=='noun'
  if j is not None:
   assert a['senses'][j]['glosses']==gloss and a['senses'][j].get('id')==tid
  vals=a['senses'] if j is None else [a['senses'][j]]
  ev[i]=dict(source_edition=edition,raw_sha256=h,word=name,pos=a['pos'],slot=j,source_sense_id=tid,
     etymology=a['etymology_text'],senses=[{k:b.get(k) for k in ('id','glosses','form_of','alt_of')}for b in vals])
assert len(ev)==len(selector)
print(json.dumps(ev,ensure_ascii=False,sort_keys=True,separators=(',',':')))

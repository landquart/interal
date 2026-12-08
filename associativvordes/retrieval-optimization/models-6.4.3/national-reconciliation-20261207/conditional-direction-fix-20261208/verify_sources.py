import gzip,hashlib,json,sys
from pathlib import Path
from apply_batch5 import H,J,req,sha
D=json.loads(Path('decisions5.json').read_text())
p=Path(sys.argv[1])
signed='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
req(sha(p)==signed,'exact source edition required')
docs={}
def add(n,w,digest,slot=None,source_id=None,gloss=None):
 z=docs.setdefault(n,(w,digest,[]))
 req(z[:2]==(w,digest),'conflicting citation')
 if slot is not None:z[2].append((slot,source_id,gloss))
for name in D:
 leaves=[v for v in map(json.loads,gzip.open('direct-suffix-leads.jsonl.gz','rt')) if v['row']['reference']==name]
 req(len(leaves)==1,'ambiguous source slot: '+name)
 z=leaves[0]['row']; src=z['source']
 req(src[0]==signed,'unapproved source')
 add(src[1],name.split("\t")[0],src[3],src[2],src[4],z['slot']['glosses'])
 v=[a for a in map(json.loads,gzip.open('exact-parent-articles.jsonl.gz','rt')) if a['line']==D[name][1] and a['source_sha256']==src[0]]
 req(len(v)==1 and v[0]['word']==leaves[0]['base'],'parent identity failure: '+name)
 a=v[0];add(a['line'],a['word'],a['raw_sha256'])
result={}
with gzip.open(p,'rb') as f:
 for i,line in enumerate(f,1):
  if i not in docs:continue
  name,digest,scope=docs[i];row=json.loads(line)
  req(name==row['word'] and hashlib.sha256(line.rstrip(b'\r\n')).hexdigest()==digest,'physical line mismatch')
  for s,src,gloss in scope:
   v=row['senses'][s]
   req(v.get('id')==src and v.get('glosses',[])==gloss,'source sense mismatch: '+name)
  result[i]={'word':name,'raw_sha256':digest,'exact_senses':[s for s,_,_ in scope]}
  if len(result)==len(docs):break
req(len(result)==len(docs),'missing source lines')
print(J(dict(edition=signed,articles=result,count=len(result))))

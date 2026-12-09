import gzip,hashlib,json,sys
from pathlib import Path
src=Path(sys.argv[1]); src_expected='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
with src.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==src_expected
wanted={(9714,2):'anime',(93942,1):'expositional',(133145,0):'aftermarket',(485358,0):'infractible',(625252,0):'stableyard',(31013,4):'sally',(81514,0):'undercurrent',(527868,0):'fanac'}
targets={i:(j,w) for (i,j),w in wanted.items()}; out=[]
with gzip.open(src,'rb') as f:
 for i,b in enumerate(f,1):
  if i not in targets: continue
  j,w=targets[i]; r=json.loads(b); assert r['word']==w and r['lang_code']=='en'
  s=r['senses'][j]; out.append(dict(word=w,row=i,slot=j,pos=r['pos'],row_sha256=hashlib.sha256(b).hexdigest(),
      etymology_text=r.get('etymology_text'),glosses=s.get('glosses'),raw_glosses=s.get('raw_glosses'),tags=s.get('tags'),example_count=len(s.get('examples') or []),source_examples=s.get('examples')))
  if len(out)==len(targets):break
assert len(out)==len(targets)
Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')

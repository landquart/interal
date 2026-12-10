"""Audit components and joined phrases, not wordlist absence as a phrase frequency."""
from pathlib import Path
import json,re,sys
from concurrent.futures import ProcessPoolExecutor
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d196-en-native-bulk'))
import source as s
cfg=json.loads((here/'targets.json').read_text())
raw={k:v for m in cfg.values() for k,v in m.items()}
patterns={}
for k,v in raw.items():
 if isinstance(v,str):patterns[k]=v
 else:
  terms=k.split()
  assert len(terms)==2 and len(v)==3
  for key,pat in zip([*terms,k],v,strict=True):
   if key in patterns:assert (patterns[key]==pat),key
   else:patterns[key]=pat
s.FLAT=patterns
s.REG={k:re.compile(v) for k,v in s.FLAT.items()}
s.PAT=re.compile('|'.join(f'(?:{p})' for p in sorted(set(s.FLAT.values()))))
assert all(k in s.keys(s.normal(k)) for k in patterns)
if __name__=='__main__':
 web,r16,r18,wheel,approved,out=map(Path,sys.argv[1:])
 with ProcessPoolExecutor(3) as e:
  tasks=[e.submit(s.web_replay,web,approved),e.submit(s.subtitle_replay,2016,r16,wheel,approved),e.submit(s.subtitle_replay,2018,r18,wheel,approved)]
  rows=[f.result() for f in tasks]
 out.write_text(s.J(rows)+'\n')
 print([(x['source'],x['rows'],sum(map(len,x['observations'].values()))) for x in rows])

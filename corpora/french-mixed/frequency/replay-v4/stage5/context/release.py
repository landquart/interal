"""Frozen whitelist of R3 exact context families. Own additive fallback."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import Context
class Release(Context):
 def __init__(self,path):
  p=Path(path);d=json.loads(p.read_bytes())
  if d['version']!='FRCTX-R3-r1':raise ValueError('bad version')
  for n,sha in d['files'].items():
   if hashlib.sha256((p.parent/n).read_bytes()).hexdigest()!=sha:raise ValueError('input drift: '+n)
  super().__init__(p.parent/'candidate.json')
  self.exclude=set(d['blocked_surfaces'])
  self.r={k:v for k,v in self.r.items() if k.split('|',1)[0] in d['families']}
 def predict(self,p,s,n):
  if s in self.exclude:return None
  out=super().predict(p,s,n)
  return out if out and out[1]=='R' else None
def load(path):return Release(path)

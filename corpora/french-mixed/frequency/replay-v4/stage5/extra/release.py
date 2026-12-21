"""Non-corrective V4 contextual overlay; two separately held-out public gates."""
import importlib.util,hashlib,json
from pathlib import Path
class Release:
 def __init__(self,path):
  p=Path(path); m=json.loads(p.read_bytes())
  if m['version']!='FR-V4-context-R4-candidate':raise ValueError('bad release')
  self.validator=[]
  for part in m['parts']:
   src=p.parent/part['code']; review=p.parent/part['audit']
   for pth,sha in ((src,part['code_sha256']),(review,part['audit_sha256'])):
    if hashlib.sha256(pth.read_bytes()).hexdigest()!=sha:raise ValueError('R4 input drift '+str(pth))
   spec=importlib.util.spec_from_file_location('r4_context_'+src.stem,src)
   mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
   a=json.loads(review.read_bytes())
   if a['guard_sha']!=part['code_sha256'] or a['enabled']!=part['enabled']:raise ValueError('R4 gate drift')
   self.validator.append(mod.Guard(a['enabled']))
 def admit(self,sen,i,j):
  for g in self.validator:
   x=g.admit(sen,i,j)
   if x:return x
def load(path):return Release(path)

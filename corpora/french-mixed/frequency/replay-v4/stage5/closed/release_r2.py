"""Frozen precision-filtered additive R2 fallback; distinct from R1."""
from pathlib import Path
import hashlib,json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from candidate_r2 import load as propose
from closed_fr import fold
def sha(f):
 with open(f,'rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
class Validator:
 def __init__(self,path):
  p=Path(path); self.policy=json.loads(p.read_bytes())
  if self.policy['version']!='FR-context-r2.1':raise ValueError('bad version')
  for name,expected in self.policy['inputs'].items():
   if sha(p.parent/name)!=expected:raise ValueError('R2 manifest drift: '+name)
  self.proposal=propose(p.parent/'closed-r1.json')
  self.base=self.proposal.base
 def admit(self,sen,i,j):
  r=self.proposal.admit(sen,i,j)
  if r not in self.policy['enabled']:return None
  w=sen[i][2][j]
  if fold(w[0]) in self.policy['blocked_surfaces'].get(r,[]):return None
  return r
def load(path):return Validator(path)

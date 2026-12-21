"""Regression fixture only. Exercises real block writer through a deterministic stub; never inserts test strings into a corpus."""
from __future__ import annotations
import hashlib,importlib.util,io,json,re,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as N
import zstandard as z

def load(p):
 orig=sys.argv[:];sys.argv=[str(p),'input-not-used','test-only']
 try:
  s=importlib.util.spec_from_file_location('pipeline_under_test',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
 finally:sys.argv=orig
class Stub:
 def __init__(self,mode):self.chunks=[];self.mode=mode;self.calls=0
 def bulk_process(self,ss):
  self.calls+=1;res=[]
  for s in ss:
   self.chunks.append(s); ww=[]
   for mo in re.finditer(r'\S+',s):
    a,b=mo.span();w=N(text=s[a:b],lemma=s[a:b].lower(),upos='NOUN',feats=None,start_char=a,end_char=b);ww.append(N(text=s[a:b],start_char=a,end_char=b,words=[w]))
   res.append(N(sentences=[N(tokens=ww)]))
  if self.mode=='drop' and self.calls==2:res.pop()
  if self.mode=='empty' and self.calls==2:res[-1]=N(sentences=[])
  return res
def check(p,mode):
 m=load(p)
 with tempfile.TemporaryDirectory() as output:
  m.ROOT=Path(output);m.pipe=Stub(mode);rows=[]
  for i in range(23):
   # 23 docs, one large (>2 chunks), a second docs-per-group, forced <48k chunks-per-call.
   text=(f'xx{i:02d} '+('soleil '*(4200 if i==10 else 1300))).rstrip(); rows.append(dict(_index=i,id=f'test-d{i:02d}',text=text,sha256=hashlib.sha256(text.encode()).hexdigest(),source='fixture-only',genre='fixture-only',words=len(text.split())))
  expected=[s for r in rows for _,s in m.split(r['text'])];stat=m.one((9000,rows));assert m.pipe.chunks==expected,('missing or duplicated source chunks',len(m.pipe.chunks),len(expected))
  with (m.ROOT/'blk-09000.jsonl.zst').open('rb') as f,z.ZstdDecompressor().stream_reader(f) as zf:
   d=list(map(json.loads,io.TextIOWrapper(zf)))
  assert [r[:6] for r in d]==[[r['_index'],r['id'],r['source'],r['genre'],r['sha256'],r['words']] for r in rows];
  for r,out in zip(rows,d,strict=True):
   got=[(a,b,w[0][0]) for s in out[6] for a,b,w in s];gold=[(q.start(),q.end(),q.group()) for q in re.finditer(r'\S+',r['text'])];assert got==gold,(r['id'],len(got),len(gold))
  assert stat['analyzer_words_with_punct']==sum(r['words'] for r in rows);assert m.pipe.calls>=5 and len(expected)>len(rows);return {'docs':len(rows),'expected_chunks':len(expected),'calls':m.pipe.calls,'lexical_fixture_units':stat['analyzer_words_with_punct']}
if __name__=='__main__':
 out={};source=Path(sys.argv[1]);out['good']=check(source,'normal');
 for negative in ('drop','empty'):
  try:check(source,negative)
  except (AssertionError,ValueError) as err:out[negative]={'detected':True,'error':str(err)}
  else:raise RuntimeError('invalid model response was silently accepted: '+negative)
 if len(sys.argv)>2:
  try:check(Path(sys.argv[2]),'normal')
  except (AssertionError,ValueError) as err:out['legacy_failure_reproduced']={'detected':True,'error':str(err)}
  else:raise RuntimeError('regression fixture failed to expose old bug')
 print(json.dumps(out,indent=2))

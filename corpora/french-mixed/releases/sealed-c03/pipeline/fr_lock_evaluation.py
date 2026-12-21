#!/usr/bin/env python3
"""Lock a development/evaluation split before any within-corpus tuning. Never open evaluation labels."""
import json,re,hashlib,hmac,io,os,heapq,sqlite3
from pathlib import Path
import zstandard as z
from fr_screen import WORD
from fr_work_boundaries import work,auth
from fr_freeze_c03 import DROP
SEED=b'Interal-French-C03-independent-cluster-v1-2026-12-21'
H=lambda k:hashlib.sha256(SEED+b'\0'+k.encode()).hexdigest()
def groups(d):
 s=d['source'];g=d['genre'];o=str(d.get('original_id') or d['id']);keys=['orig|'+s+'|'+o]
 if g=='fiction':
  keys+=['work|'+s+'|'+work(d)];keys+=['literary-author|'+a for a in auth(d.get('author')) if a not in ('','unknown','anonyme','anonymous','not documented')]
 if g=='speech':
  rec=str(d.get('recording_id') or d.get('upstream_recording_id') or o.split(':')[0] if d.get('source')=='parlamint_fr' else d.get('recording_id') or d.get('upstream_recording_id') or o)
  keys+=['recording|'+s+'|'+rec]
  # Parliamentary speakers recur across sessions. Keep that entire source in reserved evaluation, not development.
  if s=='parlamint_fr':keys+=['no-tuning-parliament-FR']
  for name in ('participant_ids','speaker_ids'):
   ids=d.get(name)
   if not isinstance(ids,list):continue
   for x in ids:
    if isinstance(x,str) and re.fullmatch(r'(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9._:-]{7,120}',x) and not re.fullmatch(r'(?i)(speaker|locuteur|interviewer|s)[-_.:]?\d+',x):keys.append('speaker|'+s+'|'+x)
 return keys
class Union:
 def __init__(self):self.f={}
 def root(self,h):
  c=h
  while c!=self.f.get(c,c):c=self.f[c]
  while h!=c:x=self.f[h];self.f[h]=c;h=x
  return c
 def join(self,a,b):
  a,b=self.root(a),self.root(b)
  if a!=b:self.f[max(a,b)]=min(a,b)
def rows(path):
 with Path(path).open('rb') as f,z.ZstdDecompressor().stream_reader(f) as r:
  for line in io.BufferedReader(r):
   d=json.loads(line)
   if (d['source'],str(d['original_id'])) in DROP:continue
   yield d
def build(input,out):
 out=Path(out);out.mkdir(exist_ok=True,parents=True);u=Union();doc=[]
 for d in rows(input):
  # Hash upstream anonymous IDs so no named speaker data is exported in folds.
  kk=[H(k)[:32] for k in groups(d)];anchor=kk[0]
  for other in kk[1:]:u.join(anchor,other)
  doc.append((d['id'],anchor,d['source'],d['genre'],d['words']))
 group_no_tune=u.root(H('no-tuning-parliament-FR')[:32])
 col={};counts={};ds={};rfiles={}
 for name in ('development','evaluation_A','evaluation_B','production'):
  rfiles[name]=(out/(name+'.ids')).open('w');counts[name]={};ds[name]=set()
 with (out/'cluster_assignments.jsonl').open('w') as f:
  for i,s,sr,g,n in doc:
   c=u.root(s);p=int(H('role|'+c)[:8],16)%1000
   name=('evaluation_A' if c==group_no_tune or p<170 else 'evaluation_B' if p<320 else 'development' if p<435 else 'production')
   f.write(json.dumps([i,c,name],separators=(',',':'))+'\n');rfiles[name].write(i+'\n');col[i]=name;ds[name].add(c);counts[name][g]=counts[name].get(g,0)+n
 for f in rfiles.values():f.close()
 assert not (ds['development']&ds['evaluation_A'] or ds['development']&ds['evaluation_B'] or ds['evaluation_A']&ds['evaluation_B'])
 choose={}
 for d in rows(input):
  if col[d['id']]!='development':continue
  # Each dev item is a complete short context from one original document, independent of production predictions.
  g=d['genre'];w=d['words'];h=int(H('dev-sentence|'+d['id'])[:15],16);lst=choose.setdefault(g,[])
  if len(lst)>=30 and -h<=lst[0][0]:continue
  ws=list(WORD.finditer(d['text'])); 
  if len(ws)<5:continue
  j=h%(max(1,len(ws)-25)); end=min(len(ws),j+25);a,b=ws[j].start(),ws[end-1].end()
  v={'doc_id':d['id'],'genre':g,'source':d['source'],'start_char':a,'end_char':b,'text':d['text'][a:b],'role':'development-only'}
  heapq.heappush(lst,(-h,d['id'],v))
  if len(lst)>30:heapq.heappop(lst)
 with (out/'development-excerpts-only.jsonl').open('w') as f:
  for g in sorted(choose):
   for _,__,x in sorted(choose[g],reverse=True):f.write(json.dumps(x,ensure_ascii=False)+'\n')
 stats={'source':'C03/three frozen exclusions','rows':len(col),'word_counts':counts,'clusters':{k:len(v) for k,v in ds.items()},'overlap_dev_vs_evaluation':0,'cluster_scope':'original record; global documented literary authors and work; speech recording and trustworthy scoped anonymous participant IDs where supplied; all ParlaMint withheld from development. Unknown cross-source speakers and uncredited authors are not claimed isolated.','sampling_note':'A/B are disjoint whole-cluster frames. Parliamentary speech is certainty-included in A and absent from B, requiring separate stratum weights. Estimate target using documented genre/cluster weights and report missing support, not naive averages.'}
 assert len(col)==233463 and sum(sum(x.values()) for x in counts.values())==46124167
 (out/'split-manifest.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2));print(json.dumps({k:stats[k] for k in ('rows','clusters','overlap_dev_vs_evaluation')}),flush=True)
if __name__=='__main__':import sys;build(*sys.argv[1:])


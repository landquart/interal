#!/usr/bin/env python3
"""Isolated dependency-cache/rollback controls; not production data or a full linguistic test."""
import copy,hashlib,json,math,sqlite3,time
from pathlib import Path
R=Path(__file__).parent.resolve();O=R/'result';
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def h(x):return hashlib.sha256(canon(x).encode()).hexdigest()
class Build:
 def __init__(self,source,cache=None):self.s=source;self.c={} if cache is None else cache;self.trace={}
 def task(self,key,data,deps,fn):
  sig=h([key,data,[(k,self.trace[k]['hash']) for k in deps]])
  if key in self.c and self.c[key][0]==sig:out=self.c[key][1];hit=True
  else:out=fn();self.c[key]=(sig,copy.deepcopy(out));hit=False
  self.trace[key]={'hash':h(out),'input_hash':sig,'cache_hit':hit};return out
 def run(self):
  out={}
  for family,rows in sorted(self.s['families'].items()):
   candidates=sorted(rows);sc=[]
   for i in candidates:
    x=rows[i];key=family+'/'+i;ids=[key+'/identity',key+'/etymology',key+'/morphology',key+'/eligibility',key+'/frequency'];identity=self.task(ids[0],[x['language'],x['word'],x['sense']],[],lambda:[x['language'],x['word'],x['sense']]);et=self.task(ids[1],x['etymology'],[ids[0]],lambda:x['etymology']);mo=self.task(ids[2],x['morphology'],[ids[0]],lambda:x['morphology']);elig=self.task(ids[3],x['nondeformed'],ids[:3],lambda:et and x['nondeformed']);f=self.task(ids[4],x['ipm'],[ids[0]],lambda:min(100,math.log1p(sum(x['ipm'])/len(x['ipm']))/math.log(301)*100) if x['ipm'] else None)
    sc.append({'id':i,'identity':identity,'eligibility':elig,'F':f,'model':mo,'depkeys':ids})
   out[family]=self.task(family+'/representatives',None,[k for x in sc for k in x['depkeys']],lambda:{m:max((x for x in sc if x['eligibility'] and x['model']==m and x['F'] is not None),key=lambda x:x['F'])['id'] for m in set(x['model'] for x in sc if x['eligibility'] and x['F'] is not None)})
  return out

def main():
 t=time.monotonic();base={'families':{'a':{'a1':{'language':'en','word':'fixture-a1','sense':'s1','etymology':True,'morphology':'m1','nondeformed':True,'ipm':[10]},'a2':{'language':'en','word':'fixture-a2','sense':'s2','etymology':True,'morphology':'m1','nondeformed':True,'ipm':[5]},'a3':{'language':'en','word':'fixture-a3','sense':'s3','etymology':False,'morphology':'m2','nondeformed':True,'ipm':[50]}},'b':{'b1':{'language':'fr','word':'fixture-b1','sense':'s1','etymology':True,'morphology':'m1','nondeformed':True,'ipm':[4]}}}}
 b=Build(base);baseline=b.run();cache=copy.deepcopy(b.c);scenarios=[]
 def check(name,change):
  s=copy.deepcopy(base);change(s['families']['a']);inc=Build(s,copy.deepcopy(cache));got=inc.run();clean=Build(s);want=clean.run();assert got==want
  assert all(v['cache_hit'] for k,v in inc.trace.items() if k.startswith('b/'));assert all(inc.trace[k]['hash']==v['hash'] and inc.trace[k]['input_hash']==v['input_hash'] for k,v in clean.trace.items())
  rollback=Build(base,copy.deepcopy(inc.c));assert rollback.run()==baseline
  scenarios.append({'scenario':name,'equivalent':True,'unchanged_family_reused':True,'rollback_equal':True,'recomputed':[k for k,v in inc.trace.items() if not v['cache_hit']],'result':got})
 check('add_frequency_source',lambda x:x['a1']['ipm'].append(20));check('add_etymological_source',lambda x:x['a3'].update(etymology=True));check('add_morphological_source',lambda x:x['a2'].update(morphology='m2'));check('new_admissible_correspondence',lambda x:x['a3'].update(etymology=True,nondeformed=True));check('new_derivative',lambda x:x.update(a4={**x['a1'],'word':'fixture-a4','ipm':[40]}));check('correct_sense',lambda x:x['a1'].update(sense='corrected'));check('correct_wrong_etymology',lambda x:x['a1'].update(etymology=False));check('change_representative',lambda x:x['a2'].update(ipm=[100]));check('restore_excluded',lambda x:x['a3'].update(etymology=True));
 # Preserve prior revision snapshots and prove a failed transaction has no visible result.
 db=sqlite3.connect(':memory:');db.execute('create table snapshot(id text primary key,payload text)');db.execute('insert into snapshot values (?,?)',(h(base),canon(base)));db.commit()
 try:
  with db:db.execute('insert into snapshot values (?,?)',('partial','{}'));raise RuntimeError('controlled failure')
 except RuntimeError:pass
 assert db.execute('select * from snapshot').fetchall()==[(h(base),canon(base))]
 result={'schema':'stage64-update-controls/1','isolated_fixture':True,'full_production_invalidation_proven':False,'scenarios':scenarios,'transaction_failure_rollback':True,'seconds':time.monotonic()-t}
 (O/'update-controls.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('PASS',len(scenarios))
if __name__=='__main__':main()

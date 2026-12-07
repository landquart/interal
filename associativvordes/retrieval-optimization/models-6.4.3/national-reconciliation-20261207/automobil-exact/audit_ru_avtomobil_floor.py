"""Independent boundary audit: exact complete table diffs and arithmetic rederivation."""
import argparse,contextlib,gzip,hashlib,itertools,json,math,shutil,sqlite3,tempfile
from pathlib import Path
from apply_ru_avtomobil_floor import D,L,M,S,SID,EXT,UP,EXT_ROWS,TABLES,apply,plan,AFTER,K,PS,STATE
def h(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ck(v,s):
 if not v:raise AssertionError(s)
def rd(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
KEYS={'ipm_lexeme_source':[('lexeme_id',L)],'ipm_lexeme':[('id',L)],'binding':[('membership_id',S)],'stage643_frequency_replay':[('lexeme_id',L)],'stage643_membership_ipm':[('scope',S)],'direct_preferred_model':[('scope',S)],'stage643_model_rank':[('model',M)],'stage643_working_rank':[('model',M)],'stage643_current_recorded_pool':[('model',M)]}
FIELDS={'ipm_lexeme_source':{'ipm_lower','state','evidence'},'ipm_lexeme':{'F_lower','payload'},'binding':{'F_lower','typed_frequency'},'stage643_frequency_replay':{'payload'},'stage643_membership_ipm':{'ipm_lower','state'},'direct_preferred_model':{'F_lower'},**{t:{'payload'} for t in (*TABLES,'stage643_current_recorded_pool')}}
REQUIRED=set(KEYS)-{'direct_preferred_model'}
RNC='ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json'
WAC='ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json'
RESULT={SID:(27.493648,50.953149,None,4205),RNC:(205.677531,205.677531,205.677531,13213),WAC:(228.776133,228.776133,228.776133,335115)}
def audit(a,b):
 schema="select name,sql from sqlite_schema order by type,name"
 ck(a.execute(schema).fetchall()==b.execute(schema).fetchall(),'schema changed')
 tbls=[t[0] for t in a.execute("select name from sqlite_schema where type='table' and name not like 'sqlite_%' order by name")]
 counts={}; visited=0
 for t in tbls:
  des=a.execute(f'pragma table_info("{t}")').fetchall(); cols=[q[1] for q in des]
  pk=[q[1] for q in sorted((q for q in des if q[5]),key=lambda q:q[5])]
  order=','.join(f'"{c}"' for c in pk) if pk else 'rowid'
  q=f'select * from "{t}" order by {order}'
  for old,new in itertools.zip_longest(a.execute(q),b.execute(q)):
   visited+=1
   ck(old is not None and new is not None,t+' row count changed')
   if old==new:continue
   ck(t in KEYS,'unexpected modified table '+t)
   ck(all(old[cols.index(k)]==new[cols.index(k)]==v for k,v in KEYS[t]),'unexpected modified key '+t)
   changed={k for k,x,y in zip(cols,old,new) if x!=y}
   expected=FIELDS[t]
   if t in ('ipm_lexeme_source','stage643_membership_ipm'):
    src=old[cols.index('source_id')];ck(src in (SID,RNC,WAC),'unexpected source update')
    if src!=SID:expected=expected|{'lexical_point_ipm'}
   ck(changed==expected,f'{t} field scope changed: {changed}')
   counts[t]=counts.get(t,0)+1
 ck(REQUIRED<=set(counts)<=set(KEYS) and all(v==({'stage643_current_recorded_pool':2,'ipm_lexeme_source':3,'stage643_membership_ipm':3}.get(t,1)) for t,v in counts.items()),'unexpected difference census')
 for sid,(lo,hi,pt,n) in RESULT.items():
  x=b.execute('select ipm_lower,ipm_upper,lexical_point_ipm,evidence,state from ipm_lexeme_source where lexeme_id=? and source_id=?',(L,sid)).fetchone()
  ck(x[:3]==(lo,hi,pt) and x[4]==(PS if pt is not None else STATE),'wrong source interval')
  ev=json.loads(x[3]);new=ev['proofs'][-1]
  ck(not ev['sense_IPM_certified'] and not new['sense_IPM_certified'],'sense inference')
  ck(sum((y['count'] if isinstance(y,dict) else y[3]) for y in new['raw_rows'])==n,'wrong raw total')
 calc=lambda u: math.fsum(100*math.log1p(y)/math.log(301)/3 for y in [u,205.677531,228.776133])
 fl,fu,p=b.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(L,)).fetchone()
 ck(abs(fl-calc(RESULT[SID][0]))<1e-12 and abs(fu-calc(RESULT[SID][1]))<1e-12 and fl>65.67649720220649>UP,'fixed-method arithmetic mismatch')
 ck(json.loads(p)['F']==[fl,fu] and all(json.loads(p)['IPM'][s]==list(v[:2]) for s,v in RESULT.items()),'profile inconsistent')
 for t in TABLES:
  k=json.loads(b.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,M)).fetchone()[0])
  r=json.loads(b.execute(f'select payload from {t} where model=?',(M,)).fetchone()[0])
  ck(k['documented_representative']==r['documented_representative']==L and k['possible_documented_representatives']==r['possible_documented_representatives']==[L],'wrong documented winner')
  ck(k['representative_F_lower']==fl and k['recorded_competitors']==EXT_ROWS and not k['unbounded_or_overlapping_recorded_competitors'],'wrong upper or retained external')
  ck(k['status']==r['current_recorded_pool_status']==AFTER and not k['global_certified'] and not k['coverage_complete'] and k['strict_recorded_representative']==r[K]==L,'unwarranted strict certification')
 return dict(exhaustive_base_rows_checked=visited,all_changed_rows_by_table=counts,represented_model=M,documented_only_representative=L,global_certified=False,external_unchanged=EXT)
def build(base,base_pin,lane,out):
 ck(h(base)==base_pin and not out.exists(),'unexpected baseline SHA or output already exists')
 shutil.copyfile(base,out)
 try:
  with contextlib.closing(sqlite3.connect(out)) as dest:
   dest.execute('pragma foreign_keys=on')
   state,patches=apply(dest,lane)
   ck(not state['already_applied'] and len(patches) in (13,14),'wrong update count')
   again,repeat=apply(dest,lane);ck(again['already_applied'] and not repeat,'not idempotent')
   ck(dest.execute('pragma integrity_check').fetchall()==[('ok',)] and not dest.execute('pragma foreign_key_check').fetchall(),'integrity failed')
  with contextlib.closing(rd(base)) as a, contextlib.closing(rd(out)) as b: res=audit(a,b)
  ck(h(base)==base_pin,'input mutated')
  return dict(input_sha256=base_pin,output_sha256=h(out),lane=lane,rank_formula_reused=True,idempotent=True,audit=res,replay=state)
 except BaseException:
  out.unlink(missing_ok=True)
  raise
def two_runs(lane):
 root=D.parent/'live-v122'
 pin=json.loads((root/f'{lane}.repeat1.json').read_text())['output_sha256']
 with tempfile.TemporaryDirectory(prefix='643-ru-avtomobil-audit-',dir='/dev/shm') as tmp:
  tmp=Path(tmp); base=tmp/'baseline.sqlite'
  with gzip.open(root/f'{lane}.sqlite.gz','rb') as a,base.open('wb') as b:shutil.copyfileobj(a,b)
  first=tmp/'first.sqlite'; a=build(base,pin,lane,first); first.unlink()
  second=tmp/'second.sqlite'; s=build(base,pin,lane,second)
  ck(a==s,'repeated outputs or receipts differ')
  # Probe a forged rank witness using rollback-only changes in the private second copy.
  with contextlib.closing(sqlite3.connect(second)) as j:
   j.execute('begin')
   j.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',('{}',M,TABLES[0]))
   version=j.total_changes
   try: apply(j,lane)
   except (ValueError,KeyError):pass
   else:raise AssertionError('tampered payload accepted')
   ck(j.total_changes==version,'tampered input received writes')
   j.rollback()
  a.update(independent_repeat=True,tampered_pool_rejected_without_writes=True)
  return a
if __name__=='__main__':
 cli=argparse.ArgumentParser()
 cli.add_argument('lane',choices=('less','cond'))
 cli.add_argument('--base',type=Path);cli.add_argument('--base-sha');cli.add_argument('--out',type=Path)
 opt=cli.parse_args();print(json.dumps(build(opt.base,opt.base_sha,opt.lane,opt.out) if opt.base else two_runs(opt.lane),indent=2,ensure_ascii=False,sort_keys=True))

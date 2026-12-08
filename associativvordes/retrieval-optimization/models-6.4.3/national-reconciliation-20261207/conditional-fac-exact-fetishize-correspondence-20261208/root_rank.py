"""Reconcile exact documented negative root scopes in the two experimental rank mirrors."""
import argparse,ast,collections,copy,itertools,json,shutil,sqlite3
from pathlib import Path
from root_scope import J,H,req,ro,sha,pack
import root_scope as scope
T=scope.T
POOL='stage643_current_recorded_pool'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
RANK=('stage643_model_rank','stage643_working_rank')
REFRESH='fb41b120afbbdb59329ea7ae6c98a6636704b91b1e969751e6d36ea462503e1f'
def load_refresh(path):
 req(sha(path)==REFRESH,'wrong canonical V163 ranking implementation')
 tree=ast.parse(path.read_text())
 func=next(a for a in tree.body if isinstance(a,ast.FunctionDef) and a.name=='plan')
 sub=next(a for a in func.body if isinstance(a,ast.FunctionDef) and a.name=='refresh')
 out={}
 exec(compile(ast.Module(body=[sub],type_ignores=[]),str(path),'exec'),{'req':req,'KEY':KEY},out)
 return out['refresh']
def covers_exact_readings(parts,slots):
 keys=[tuple(v["source"]) for v in slots]
 return bool(keys) and len(set(keys))==len(keys) and sorted(map(J,parts))==sorted(map(J,slots))
def build(base,queue,source,decisions,refresh):
 # root_scope validates IDs, exact source rows and anchors. It reports separately any live comparison.
 got,hold,rest=scope.build(base,queue,source,decisions)
 missing_by_source={(x['reference'],tuple(x['source'])):x for x in hold}
 decision=json.loads(decisions.read_text())
 q=scope.rows(queue)
 eligible=collections.defaultdict(list); working={}; frozen={}; removed=set(); used=set(); dropped=collections.Counter()
 with sqlite3.connect(ro(base),uri=True)as c:
  rank,archive=scope.rankmaps(c)
  for x in q:
   fam=x['family'];ref=x['reference'];src=x['source'];k=x['census_key']+':'+str(src[2])
   d=decision.get(k); old=missing_by_source.get((ref,tuple(src)))
   if not(d and old and old['rank_only']):continue
   z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0]);k2=('en',fam,ref)
   bound=c.execute('select count(*) from membership where family=? and language=? and lower(json_extract(payload,\'$.word\'))=lower(?)',(fam,'en',ref.split('\t',1)[0])).fetchone()[0]
   if bound or x['source_kind']!='primary' or x['prior_roles'] or z['all_prior_source_roles'] or z['supplementary_slots'] or x['slot']['status']!='undecided' or x['slot'].get('holds') or x['slot'].get('proofs') or x['slot'].get('model'):continue
   rs=[rank[t][k2] for t in RANK]
   if rs[0]!=rs[1] or len(rs[0])!=1 or archive[k2]:continue
   eligible[(x['census_key'],rs[0][0])].append((x,d,z))
  for (ck,m),parts in sorted(eligible.items()):
   x=parts[0][0];z=parts[0][2];fam=x['family'];ref=x['reference']
   if not covers_exact_readings([p[0]['slot'] for p in parts], z['slots']):continue
   res={}
   for t in RANK:
    r0=c.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    q0=c.execute('select payload from '+POOL+' where rank_table=? and model=?',(t,m)).fetchone()
    if not(r0 and q0):break
    frozen.setdefault((t,m),(json.loads(r0[0]),json.loads(q0[0])))
    r,p=copy.deepcopy(working.get((t,m),frozen[t,m]))
    if (p['language'],p['family'])!=('en',fam) or any(v.get(k) for v in (r,p) for k in ('coverage_complete','global_certified')):break
    a=[v for v in p['recorded_competitors'] if v[:2]==['external',ref]]
    if len(a)!=1 or r['open_external_competitors'].count(a[0][1:3])!=1:break
    res[t]=(r,p,a[0])
   if len(res)!=2 or res[RANK[0]][2]!=res[RANK[1]][2]:continue
   comparison=res[RANK[0]][2]
   for t,(r,p,a) in res.items():
    p['recorded_competitors'].remove(a);r['open_external_competitors'].remove(a[1:3]);refresh(r,p);working[t,m]=(r,p);dropped[J(a)]+=1
   removed.add((fam,ref))
   for j,(x,d,_) in enumerate(sorted(parts,key=lambda q:q[0]['source'][2])):
    src=x['source'];used.add((ck,tuple(src)))
    rec=dict(census_key=ck,language='en',family=fam,reference=ref,source=src,source_kind='primary',kind=d['kind'],status='documented_negative_root_scope_only',
       original_slot_sha256=H(x['slot']),methodology_sha256=scope.METH,condition=d,model=None,membership_admitted=False,membership_changed=False,frequency_changed=False,rank_changed=j==0,
       rank_comparison=dict(operation='retire_ineligible_typed_comparison_only',former_model=m,exact_observation_retained=comparison,original_mirrors={t:H(frozen[t,m][1])for t in RANK}))
    got.append((H(['en',fam,ref,src]),rec))
 a=collections.Counter();b=collections.Counter()
 for k,(r,p) in working.items():
  b.update(map(J,p['recorded_competitors']))
  a.update(map(J,frozen[k][1]['recorded_competitors']))
 req(a==b+dropped and len(got)==len(dict(got)) and all((v%2)==0 for v in dropped.values()),'rank conservation')
 reps={t+'|'+m:[frozen[t,m][1]['strict_recorded_representative'],p['strict_recorded_representative']] for (t,m),(r,p) in working.items() if frozen[t,m][1]['strict_recorded_representative']!=p['strict_recorded_representative']}
 rest=[x for x in rest if (x['census_key'],tuple(x['source'])) not in used]
 hold=[x for x in hold if not any((y['reference'],y['source'])==(x['reference'],x['source']) for _,y in got)]
 return sorted(got),{k:(J(r),J(p))for k,(r,p) in working.items()},rest,hold,reps,removed
def audit(base,out,proofs,expected):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0; observed=set()
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=[a[1]for a in c.execute(f'pragma anchor.table_info("{t}")')]
   order=','.join(str(i+1)for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main'))):
    if a==b:continue
    req(a and b and t in [POOL,*RANK],'unexpected original table changed: '+t)
    rank,model=b[cols.index('rank_table')]if t==POOL else t,b[cols.index('model')]
    p=cols.index('payload');req(b[p]==expected[rank,model][1 if t==POOL else 0] and a[:p]+a[p+1:]==b[:p]+b[p+1:],'unexpected rank record mutation')
    observed.add((t,rank,model))
   n+=1
  req(observed=={(t,rt,m)for rt,m in expected for t in (rt,POOL)},'rank updates incomplete')
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in proofs},'wrong scope ledger')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','source','decisions','v163-script'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args()
 proof,ex,q,held,reps,removed=build(a.base,a.queue,a.source,a.decisions,load_refresh(a.v163_script))
 req(len(proof)==3 and len(q)==12 and not held and not reps and removed=={("et11:family:fac","fetishize\tverb")}, "three exact negative scopes and the one dominated spelling required")
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(proof and not tmp.exists() and not a.out.exists(),'nothing proved or output exists')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in proof])
    for (t,m),(r,z)in sorted(ex.items()):
     req(c.execute('update '+t+' set payload=? where model=?',(r,m)).rowcount==1,'rank row missing')
     req(c.execute('update '+POOL+' set payload=? where rank_table=? and model=?',(z,t,m)).rowcount==1,'rank pool row missing')
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:pack(q,a.remainder)
 print(J(dict(scope_count=len(proof),proofs=dict(proof),remaining=len(q),removed_typed_comparisons=sorted(removed),representative_changes=reps,held=held,original_tables_validated=audit(a.base,a.audit,proof,ex) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()

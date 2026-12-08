"""Reconcile only exact current/retired comparisons for evidence-validated noun scopes."""
import argparse,ast,collections,copy,itertools,json,shutil,sqlite3
from pathlib import Path
from apply import H,J,ro,req,sha
import apply
P=Path(__file__).parent
T=apply.T
POOL='stage643_current_recorded_pool'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
RANK=('stage643_model_rank','stage643_working_rank')
SPLIT=('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history')
SCRIPT_SHA256='fb41b120afbbdb59329ea7ae6c98a6636704b91b1e969751e6d36ea462503e1f'
def load_refresh(path,expected):
 req(sha(path)==expected,'wrong original V163 program');tree=ast.parse(path.read_text())
 func=next(a for a in tree.body if isinstance(a,ast.FunctionDef) and a.name=='plan')
 sub=next(a for a in func.body if isinstance(a,ast.FunctionDef) and a.name=='refresh')
 out={}
 exec(compile(ast.Module(body=[sub],type_ignores=[]),str(path),'exec'),{'req':req,'KEY':KEY},out)
 return out['refresh']
def eligible(rows,expected):
 checked={tuple(z['source']) for _,z,_ in rows}
 if len(checked)!=len(rows):return False
 for _,z,h in rows:
  if (z['model'],h['live'],h['secondary'],h['archived'])!=(expected['target'],expected['live'],expected['live'],expected['archived']):return False
  if checked!={tuple(v) for v in h['every_primary_source']}:return False
 return True
def build(base,queue,refresh):
 proofs,_,hold=apply.build(base,queue,P/'input.json',rank_review=True)
 proofs=dict(proofs)
 expected=json.loads((P/'rank-expected.json').read_text())
 grouped=collections.defaultdict(list); receipt={}; handled=set()
 def proofref(z):return z['census_key']+':'+str(z['source'][2])
 for k,z in proofs.items():
  fref=z['family']+'|'+z['reference'];h=hold.get(proofref(z))
  if h is None:receipt[k]=z;continue
  grouped[fref].append((k,z,h))
 ruled={}
 for fref, rows in grouped.items():
  e=expected.get(fref)
  if e and eligible(rows,e):
   ruled[fref]=rows
   handled.update(proofref(z) for _,z,_ in rows)
 expected_refs={rows[0][1]['reference'] for rows in ruled.values()}
 working={}; original={}
 with sqlite3.connect(ro(base),uri=True)as c:
  archive=collections.defaultdict(list)
  for t in SPLIT:
   for old,raw in c.execute('select legacy_model,payload from '+t):
    q=json.loads(raw)
    if q.get('lane')!='cond' or q['legacy_model_survives']:continue
    for rt in RANK:
     item=q['original_rank'].get(rt)
     if not item:continue
     rp=json.loads(item[1])
     for i,v in enumerate(rp['recorded_competitors']):
      if v[:1]==['external'] and v[1] in expected_refs:
       archive[rt,old,rp['language'],rp['family'],v[1]].append((v,dict(source_table=t,ordinal=i,split_payload_sha256=H(q),rank_payload_sha256=H(rp))))
  def access(rt,m,fam):
   a=c.execute(f'select payload from {rt} where model=?',(m,)).fetchone()
   b=c.execute(f'select payload from {POOL} where rank_table=? and model=?',(rt,m)).fetchone()
   req(a and b, 'rank mirror missing')
   r,q=map(json.loads,(a[0],b[0]))
   req((q['language'],q['family'])==('en',fam),'rank language/family mismatch')
   req(not any(o.get(k) for o in (r,q) for k in ('coverage_complete','global_certified')),'do not touch certified pool')
   original.setdefault((rt,m), (r,q))
   return working.setdefault((rt,m),copy.deepcopy([r,q]))
  for fref, source_group in sorted(ruled.items()):
   key,proof,h=source_group[0]
   ref=proof['reference']; fam=proof['family']; target=proof['model']
   e=expected[fref]; src_kind=next(k for k in ('live','archived') if e[k]);old=e[src_kind][0]
   req(old!=target and len(e[src_kind])==1 and not e['live' if src_kind=='archived' else 'archived'],'rank target or source ambiguity')
   data=[]; claim=[]
   for rt in RANK:
    r,t=access(rt,target,fam)
    req(not any(v[:2]==['external',ref] for v in t['recorded_competitors']) and not any(v[0]==ref for v in r['open_external_competitors']),'destination duplicate')
    if src_kind=='live':
     a,b=access(rt,old,fam); matches=[(i,v) for i,v in enumerate(b['recorded_competitors']) if v[:2]==['external',ref]]
     req(len(matches)==1,'live source missing or duplicate')
     i,v=matches[0]
     req(a['open_external_competitors'].count(v[1:3])==1,'old exact bound mismatch')
     trace=dict(ordinal=i,original_rank_pool_sha256=H(original[rt,old][1]))
     data.append((rt,r,t,a,b,v));claim.append((v,trace))
    else:
     rows=archive[rt,old,'en',fam,ref];req(len(rows)==1,'archive source missing or duplicate')
     v,trace=rows[0];data.append((rt,r,t,None,None,v));claim.append((v,trace))
   req(claim[0][0]==claim[1][0],'exact comparison bound differs between mirrors')
   for rt,r,t,a,b,v in data:
    if a is not None:
     a['open_external_competitors'].remove(v[1:3]);b['recorded_competitors'].remove(v)
    r['open_external_competitors'].append(v[1:3]);t['recorded_competitors'].append(v)
   rank_ledger=dict(operation='move_live' if src_kind=='live' else 'restore_retired_comparison',
       source_model=old,destination_model=target,frequency_record=claim[0][0],mirrors={rt:claim[i][1] for i,rt in enumerate(RANK)},operation_owner=key)
   for k,z,_ in source_group:
    receipt[k]=z | dict(rank_changed=k==key,recorded_rank_coverage='matched_both_mirrors_with_single_reference_reconciliation',rank_ledger=rank_ledger)
  before=collections.Counter();after=collections.Counter();just_restores=collections.Counter()
  for (_,p) in original.values():before.update(J(x) for x in p['recorded_competitors'])
  for (r,p) in working.values():
   refresh(r,p);after.update(J(x) for x in p['recorded_competitors'])
  for ev in receipt.values():
   if ev['rank_changed'] and ev.get('rank_ledger',{}).get('operation')=='restore_retired_comparison':
    just_restores[J(ev['rank_ledger']['frequency_record'])]+=2
  req(before+just_restores==after,'frequency comparison conservation failed')
  reps={st+'|'+m:[original[st,m][1].get('strict_recorded_representative'),q.get('strict_recorded_representative')] for (st,m),(r,q) in working.items() if original[st,m][1].get('strict_recorded_representative')!=q.get('strict_recorded_representative')}
  return receipt,{k:(J(r),J(q))for k,(r,q)in working.items()},reps,{z:v for z,v in hold.items() if z not in handled}
def verify(previous,new,ev,ex):
 with sqlite3.connect(ro(new),uri=True)as c:
  c.execute('attach ? as anchor',(ro(previous),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,fresh=sc('anchor'),sc('main')
  req(set(fresh)-set(old)=={T} and all(fresh[k]==v for k,v in old.items()),'schema drift')
  n=0; observed=set()
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=[x[1] for x in c.execute(f'pragma anchor.table_info("{t}")')]
   order=','.join(str(i+1)for i in range(len(cols)))
   query='select * from {}."'+t+'" order by '+order
   for a,b in itertools.zip_longest(c.execute(query.format('anchor')),c.execute(query.format('main'))):
    if a==b:continue
    req(a and b and t in [POOL,*RANK],'unexpected original table changed: '+t)
    rank,model=(b[cols.index('rank_table')]if t==POOL else t),b[cols.index('model')]
    want=ex[rank,model][1 if t==POOL else 0]; p=cols.index('payload')
    req(b[p]==want and a[:p]+a[p+1:]==b[:p]+b[p+1:],'unexpected rank record mutation')
    observed.add((t,rank,model))
   n+=1
  req(observed=={(t,rt,m)for rt,m in ex for t in (rt,POOL)},'rank updates incomplete')
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in ev.items()},'wrong new entries')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
def main():
 p=argparse.ArgumentParser()
 for arg in ('base','queue','v163-script'):p.add_argument('--'+arg,type=Path,required=True)
 p.add_argument('--output',type=Path);p.add_argument('--audit',type=Path);p.add_argument('--remainder',type=Path)
 a=p.parse_args();ev,ex,reps,hold=build(a.base,a.queue,load_refresh(a.v163_script,SCRIPT_SHA256))
 n=None
 if a.output:
  req(not a.output.exists(),'output exists');tmp=a.output.with_suffix('.tmp');req(not tmp.exists(),'stale temp')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in sorted(ev.items())])
    for (t,m),(r,q) in sorted(ex.items()):
     req(c.execute(f'update {t} set payload=? where model=?',(r,m)).rowcount==1,'rank compare update failed')
     req(c.execute('update '+POOL+' set payload=? where rank_table=? and model=?',(q,t,m)).rowcount==1,'rank pool update failed')
   tmp.replace(a.output)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:
  import gzip
  recorded={(v['census_key'],tuple(v['source'])) for v in ev.values()}
  with gzip.open(a.queue,'rt')as f:remain=[q for q in map(json.loads,f) if (q['census_key'],tuple(q['source'])) not in recorded]
  a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n'for x in remain).encode(),9,mtime=0))
 if a.audit:n=verify(a.base,a.audit,ev,ex)
 print(J(dict(baseline_sha256=apply.BASE,proofs=ev,held=hold,single_reference_rank_operations=sum(z['rank_changed'] for z in ev.values()),changed_rank_models=len({m for t,m in ex}),original_tables_audited=n,strict_representative_changes=reps,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
if __name__=='__main__':main()

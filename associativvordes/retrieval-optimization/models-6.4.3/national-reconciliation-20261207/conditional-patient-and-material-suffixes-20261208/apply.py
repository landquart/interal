"""Retire only an incompatible typed comparator; retain the unresolved candidate."""
import argparse,ast,copy,itertools,json,shutil,sqlite3,gzip
from pathlib import Path
from base_rules import J,H,req,ro,sha
T='stage643_conditional_exact_patient_and_material_suffixes_20261208'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
BASE='b080a7040b96097cde502d645a2da3506acd5c4f56eea351d122aac837f9c736'
QUEUE='dc83044b326609bf50a629999518a388ce6709e00055ccb83aeaa5d3adfbdc77'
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

def build(base,queue,input_path,refresh):
 req((sha(base),sha(queue))==(BASE,QUEUE),'incorrect exact baseline')

 D=json.loads(input_path.read_text()); q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==29,'unexpected queue size')
 spec={
   'suspendee\tnoun':('et11:family:pend','suspend','8809','From suspend + -ee.','sub-','-ee:patient','pend:en:native-suffix:patient:-ee'),
   'injectate\tnoun':('et11:family:jac','inject','5577','From inject + -ate (noun-forming suffix).','in-','-ate:material','jac:en:native-suffix:material:-ate')}
 req(set(D)==set(spec),'unexpected input')
 fs={}; rec=[]; used=[]
 for x in q:
  ref=x['reference']
  if ref not in D:continue
  fam,head,mid,eq,oldfirst,first,target=spec[ref]
  d=D[ref];m=d['recorded_model'];k=x['census_key']
  req((x['family'],x['source_kind'],x['source'],k,x['slot']['glosses'],d['first_formative'],d['formation_model_key'],d['model_status'])==(fam,'primary',d['source'],d['census_key'],d['scope_gloss'],first,target,'external_only_formation_defined_not_admitted'),'changed exact record')
  req(d['source_equation']==eq and d['retains_agentive_suffix_after_root'] and not x['prior_roles'] and x['slot']['status']=='undecided' and not x['slot']['holds'] and not x['slot']['proofs'],'changed documented boundary or protected scope')
  rs={};orig={}
  with sqlite3.connect(ro(base),uri=True)as c:
   z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(k,)).fetchone()[0])
   req(z['slots']==[x['slot']] and not z['all_prior_source_roles'] and not z['supplementary_slots'],'comparator is not exact or is protected')
   req(not c.execute("select 1 from membership where family=? and language='en' and json_extract(payload,'$.word')=?",(fam,ref.split('\t')[0])).fetchone(),'would affect a membership')
   p,=c.execute('select payload from membership where id=?',('et11:membership:'+mid,)).fetchone()
   j=json.loads(p);req(j['word']==head and j['family']==fam and j['documented_model']==m and j['documented_first_component']==oldfirst,'established earlier head has changed')
   pp,=c.execute('select payload from stage643_conditional_exact_postroot_suffix_proposals_20261208 where id=?',(H(['en',fam,ref,x['source']]),)).fetchone()
   prov=json.loads(pp);req(all(prov[k]==v for k,v in d['earlier_proposal'].items()) and H(d['earlier_proposal'])==d['earlier_proposal_digest'],'prior documentary proof changed')
   for t in RANK:
    [pool]=[(model,json.loads(txt)) for model,txt in c.execute('select model,payload from '+POOL+' where rank_table=?',(t,)) if any(v[:2]==['external',ref] for v in json.loads(txt)['recorded_competitors'])];req(pool[0]==m,'already has another live comparator')
    r=json.loads(c.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]);p=pool[1]
    req((p['language'],p['family'])==('en',fam) and not any(v.get(k) for v in (r,p) for k in ('coverage_complete','global_certified')),'do not touch certified or mismatched comparison')
    [elt]=[v for v in p['recorded_competitors'] if v[:2]==['external',ref]];req(r['open_external_competitors'].count(elt[1:3])==1,'mismatched bound')
    old=p.get('strict_recorded_representative');orig[t]=H(p)
    before=copy.deepcopy(p['recorded_competitors']);p['recorded_competitors'].remove(elt);r['open_external_competitors'].remove(elt[1:3]);refresh(r,p)
    req(p['recorded_competitors']==[v for v in before if v!=elt] and p.get('strict_recorded_representative')==old,'other comparisons or representative changed')
    rs[t]=elt;fs[t,m]=(J(r),J(p))
  req(rs[RANK[0]]==rs[RANK[1]],'old bound mirror disagreement')
  proof=dict(d,language='en',family=fam,reference=ref,kind='documented_distinct_exact_native_suffix_formation',methodology_sha256=METH,original_slot_sha256=H(x['slot']),retained_observation=rs[RANK[0]],previous_pool_sha256=orig,membership_changed=False,frequency_changed=False,formation_scope_resolved=True,admission_still_separate=True)
  rec.append((H(['en',fam,ref,x['source']]),proof));used.append(ref)
 req(len(rec)==2 and len(fs)==4,'unmatched exact scopes')
 return sorted(rec),fs,[v for v in q if v['reference'] not in used]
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
 for a in ('base','queue','input','v163-script'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,ex,q=build(a.base,a.queue,a.input,load_refresh(a.v163_script))
 if a.out:
  tmp=a.out.with_suffix('.tmp'); req(not tmp.exists() and not a.out.exists(),'destination exists')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h])
    for (t,m),(r,z) in sorted(ex.items()):
     req(c.execute('update '+t+' set payload=? where model=?',(r,m)).rowcount==1,'missing rank')
     req(c.execute('update '+POOL+' set payload=? where rank_table=? and model=?',(z,t,m)).rowcount==1,'missing current pool')
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n' for x in q).encode(),9,mtime=0))
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=len(q),rank_oddities_retired=2,retired_bound_preserved_for_separate_admission=True,original_tables_validated=audit(a.base,a.audit,h,ex) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()

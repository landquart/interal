"""Apply exact negative evidence and alternate-route receipts without assigning models."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='6dafb55e4695563143ec0ef6627002ccf8264b29e6592aa79258ff4d1276e46f'
QUEUE='b958ea61a441d1582710490b8ceed90ec04065fd50b32d6484a53e645ea256f6'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_inconsequence_abstract_latin_route_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'


KEY='4aed329c0d8ee47e95c1574bc4aa23e83dc61fbf00b670f56c83f20dc05188ef'
FAM='et11:family:sequ'
REF='inconsequence\tnoun'
MODEL='stage643:model:sequ:en:latin-pivot:consequens'
OTHER='stage643:model:sequ:en:prefix:continuous_following:con'
PREV='stage643_conditional_alternative_named_rank_impact_20261208'
def exact(d):
 a=d['sources']
 return (d['reference']==REF and d['family']==FAM and d['source'][2]==0 and
         a['ramus']['year']==1572 and a['ramus']['printed_page']==87 and a['ramus']['visually_verified'] is True and a['ramus']['image_sha256']=='485cbbf7a8a1d51243cceceaec9e12131994b5af7107473487a82de46bc15614' and
         a['fraunce']['year']==1588 and a['fraunce']['tcp_id']=='A01231' and
         a['exact_abstract_scope'] is True and a['confirmatory_parallel'] == ['truth_falsehood_for_axiom','consequence_inconsequence_for_syllogism','order_confusion_for_method'] and
         a['countable_left_open'] is True and a['historical_pivot']=='consequens')
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong exact ledger state')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==12,'queue size mismatch')
 d=json.loads(inputs.read_text());req(exact(d),'wrong scope or evidence')
 hits=[x for x in q if x['census_key']==KEY];req(len(hits)==2 and {x['source'][2] for x in hits}=={0,1},'secondary scope absent')
 x,y=sorted(hits,key=lambda r:r['source'][2]);s=x['source']
 req((x['census_key'],x['family'],x['reference'],s,x['slot']['glosses'],H(x['slot']))==(KEY,d['family'],d['reference'],d['source'],d['source_gloss'],d['source_slot_sha256']),'changed exact source')
 req(all(v['source_kind']=='primary' and v['slot']['status']=='undecided' and not v['prior_roles'] and not v['slot']['proofs'] and not v['slot']['holds'] for v in (x,y)),'prior restrictions')
 ids=[H(['en',x['family'],x['reference'],v['source']]) for v in (x,y)]
 with sqlite3.connect(ro(base),uri=True)as c:
  (model_payload,)=c.execute('select payload from model where id=?',(MODEL,)).fetchone()
  mt=json.loads(model_payload)
  req(mt['family']==FAM and mt['language']=='en' and mt['first_postroot_formative']=='consequens' and mt['shared_prefix_not_a_model_merge_key'] is True,'wrong established relative formative')
  prior=[]
  for key,scope in zip(ids,[x,y]):
   (v,)=c.execute('select payload from '+PREV+' where id=?',(key,)).fetchone()
   z=json.loads(v);req(z['source']==scope['source'] and z['source_slot_sha256']==H(scope['slot']) and z['disposition']=='remain_open','prior counterfactual changed')
   prior.append((hashlib.sha256(v.encode()).hexdigest(),z['route_comparison']))
  r0,r1=map(dict,(z for _,z in prior))
  req(r0['routes']==r1['routes'] and {a['model'] for a in r0['routes']}=={MODEL,OTHER},'routes changed')
  for r in r0['routes']:
   ms={t:json.loads(p) for t,p in c.execute('select rank_table,payload from stage643_current_recorded_pool where model=?',(r['model'],))}
   req(set(ms)=={'stage643_model_rank','stage643_working_rank'},'missing rank mirror')
   req(all((m['representative_F_lower'],m['documented_representative'],m['family'],m['language'])==(r['lower_F'],r['documented_representative'],FAM,'en') for m in ms.values()),'rank anchor differs')
   req(r['strict_below'] and r['typed_upper_F'] < r['lower_F'],'historical bound no longer strict')
   if r['model']==OTHER:
    req(all([v[3] for v in m['recorded_competitors'] if v[0]=='external' and v[1]==REF]==[r['typed_upper_F']] for m in ms.values()),'shared exact spelling comparison changed')
  (r,)=c.execute("select count(*) from membership where family=? and language='en' and json_extract(payload,'$.word')='inconsequence'",(FAM,)).fetchone()
  req(r==0,'scope is already an accepted membership')
 doc=dict(d,census_key=KEY,disposition='documented_abstract_scope_only',methodology_sha256=METH,kind='documented_abstract_latin_route_aligned_in_parallel_text',status='exact_abstract_formation_only_countable_and_frequency_separate',documentary_model=MODEL,other_source_unchanged=y['source'],prior_rank_counterfactuals=prior,admission=False,ranking_changed=False,frequency_changed=False)
 rest=[v for v in q if v is not x]
 req(len(rest)==11 and y in rest,'wrong remainder')
 return [(ids[0],doc)],rest,[ids[1]]
def audit(base,out,proofs):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=c.execute('pragma anchor.table_info("'+t+'")').fetchall()
   order=','.join(str(i+1) for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   req(all(a==b for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main')))),'original table changed: '+t)
   n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in proofs},'wrong scope output')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','input'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,q,held=build(a.base,a.queue,a.input)
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(h and not a.out.exists() and not tmp.exists(),'nothing proved or output exists')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h])
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n'for x in q).encode(),9,mtime=0))
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=len(q),held=held,original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()


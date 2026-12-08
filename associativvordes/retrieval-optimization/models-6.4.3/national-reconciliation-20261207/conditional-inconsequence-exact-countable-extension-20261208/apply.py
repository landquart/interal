"""Apply exact negative evidence and alternate-route receipts without assigning models."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='ee01b531cd1f9f050f5c307df7c228727e66cf98d7660e901015b020772cc715'
QUEUE='eca71cf58cb3d51386ff5ae16deabe7877f69772dcdaa8a8d143a8023ef0938f'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_inconsequence_countable_extension_20261208'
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
ABSTRACT='stage643_conditional_inconsequence_abstract_latin_route_20261208'
def exact(d):
 a=d['sources']
 return (d['reference']==REF and d['family']==FAM and d['source'][2]==1 and
         a['ned']['printed_page']==171 and a['ned']['ordered_relation']=='countable instance of the abstract reading' and
         a['ned']['sense']=='1b' and a['bacon']['year']==1605 and a['bacon']['book_section']=='II.xviii.2' and
         a['bacon']['lemma_form']=='inconsequences' and a['verifies_exact_countable_reading'] is True)
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong exact ledger state')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==10,'queue size mismatch')
 d=json.loads(inputs.read_text());req(exact(d),'wrong scope or evidence')
 x,=[x for x in q if x['census_key']==KEY];s=x['source']
 req((x['census_key'],x['family'],x['reference'],s,x['slot']['glosses'],H(x['slot']))==(KEY,d['family'],d['reference'],d['source'],d['source_gloss'],d['source_slot_sha256']),'changed exact source')
 req(x['source_kind']=='primary' and x['slot']['status']=='undecided' and not x['prior_roles'] and not x['slot']['proofs'] and not x['slot']['holds'],'prior restrictions')
 k=H(['en',FAM,REF,s])
 with sqlite3.connect(ro(base),uri=True)as c:
  (p,)=c.execute('select payload from '+ABSTRACT).fetchone();a=json.loads(p)
  req(a['census_key']==KEY and a['source'][2]==0 and a['other_source_unchanged']==s and a['documentary_model']==MODEL,'abstract must be separately established')
  (v,)=c.execute('select payload from '+PREV+' where id=?',(k,)).fetchone()
  z=json.loads(v);req(z['source']==s and z['source_slot_sha256']==H(x['slot']) and z['disposition']=='remain_open','prior counterfactual changed')
  r0=z['route_comparison']
  req({r['model'] for r in r0['routes']}=={MODEL,OTHER},'routes changed')
  for r in r0['routes']:
   ms={t:json.loads(p) for t,p in c.execute('select rank_table,payload from stage643_current_recorded_pool where model=?',(r['model'],))}
   req(set(ms)=={'stage643_model_rank','stage643_working_rank'},'missing rank mirror')
   req(all((m['representative_F_lower'],m['documented_representative'],m['family'],m['language'])==(r['lower_F'],r['documented_representative'],FAM,'en') for m in ms.values()),'rank anchor differs')
   req(r['strict_below'] and r['typed_upper_F'] < r['lower_F'],'historical bound no longer strict')
   if r['model']==OTHER:req(all([v[3] for v in m['recorded_competitors'] if v[0]=='external' and v[1]==REF]==[r['typed_upper_F']] for m in ms.values()),'shared exact spelling comparison changed')
  (n,)=c.execute("select count(*) from membership where family=? and language='en' and json_extract(payload,'$.word')='inconsequence'",(FAM,)).fetchone()
  req(n==0,'scope is already an accepted membership')
 doc=dict(d,census_key=KEY,disposition='documented_countable_extension_only',methodology_sha256=METH,kind='documented_countable_instance_without_new_derivational_formative',status='formation_documented_frequency_selection_separate',documentary_model=MODEL,abstract_scope_preserved=a['source'],abstract_proof_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),prior_rank_counterfactual=r0,admission=False,ranking_changed=False,frequency_changed=False)
 rest=[v for v in q if v is not x]
 req(len(rest)==9,'wrong remainder')
 return [(k,doc)],rest,[]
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


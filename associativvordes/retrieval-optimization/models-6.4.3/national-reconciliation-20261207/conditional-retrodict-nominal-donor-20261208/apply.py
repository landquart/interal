"""Apply exact negative evidence and alternate-route receipts without assigning models."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='9c7d723ef3a4a6888a87588405bf68f6aa1c1f490fe8750dc6079f2fbc13ccd6'
QUEUE='7e7388faf1ced54edb44b8a4dd8c9c3153392bc49064884add2b30a127c8c1f5'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_retrodict_donor_conflict_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'


def validate_boundary(d):
 n=d['earlier_noun'];v=d['chronological_branch']
 return d['disposition']=='remain_open' and n['year']==1895 and n['printed_page']==311 and n['scan_page']==331 and n['url'].startswith('https://archive.org/') and 'back-formation from retrodiction' in v['finding'] and not any(d[k] for k in ('admission','ranking_changed','frequency_changed'))

def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong exact ledger state')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==21,'queue size mismatch')
 D=json.loads(inputs.read_text());a=[]
 for x in q:
  s=x['source'];k=x['census_key']+':'+str(s[2])
  if k not in D:continue
  d=D[k]; req((x['census_key'],s,x['family'],x['reference'],x['slot']['glosses'],H(x['slot']))==(d['census_key'],d['source'],d['family'],d['reference'],d['source_gloss'],d['source_slot_sha256']),'changed exact source')
  req(validate_boundary(d) and x['slot']['status']=='undecided','decision or metrics changed')
  a.append((H([x['language'],x['family'],x['reference'],s]),d | dict(methodology_sha256=METH)))
 req(len(a)==len(D)==1,'unmatched ledger scopes')
 return sorted(a),q,sorted(D)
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
 if a.remainder:shutil.copyfile(a.queue,a.remainder)
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=len(q),held=held,original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
